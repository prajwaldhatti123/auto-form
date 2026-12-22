from __future__ import annotations

from io import BytesIO

from docx import Document
from conftest import signed_in_client

client = signed_in_client("workspace-tests", demo_profile=True)


def test_profile_update_and_fill_uses_stored_profile() -> None:
    profile = client.get("/api/v1/profile")
    assert profile.status_code == 200
    fields = {field["key"]: field for field in profile.json()["fields"]}
    assert fields["full_name"]["value"] == "Ada Lovelace"
    assert fields["email"]["value"] == "ada@example.com"
    assert fields["email"]["type"] == "email"
    assert fields["message"]["type"] == "long_text"
    assert fields["website"]["type"] == "url"
    assert len(fields) == 13

    update = client.put(
        "/api/v1/profile",
        json={"values": {"website": "https://ada.dev"}},
    )
    assert update.status_code == 200
    updated_fields = {field["key"]: field for field in update.json()["fields"]}
    assert updated_fields["website"]["value"] == "https://ada.dev"

    fill = client.post(
        "/api/v1/fill",
        json={
            "url": "http://localhost:5173/demo",
            "title": "Demo application",
            "fields": [
                {
                    "id": "af-0",
                    "tag": "input",
                    "type": "url",
                    "name": "website",
                    "inputId": "website",
                    "label": "Website",
                }
            ],
        },
    )
    assert fill.status_code == 200
    assert fill.json()["fills"] == [
        {
            "id": "af-0",
            "value": "https://ada.dev",
            "matchedKey": "website",
            "label": "Website",
            "fieldType": "url",
            "kind": "matched",
            "needsReview": False,
        }
    ]

    restore = client.put(
        "/api/v1/profile",
        json={"values": {"website": "https://example.com/ada"}},
    )
    assert restore.status_code == 200

    bad = client.put("/api/v1/profile", json={"values": {"not_a_field": "x"}})
    assert bad.status_code == 422


def test_data_source_upload_detail_download_delete() -> None:
    content = "# Ada Lovelace\n\nSoftware engineer and analytical engine enthusiast.\n"
    upload = client.post(
        "/api/v1/data-sources",
        data={"name": "Ada resume"},
        files={"file": ("resume.md", content.encode(), "text/markdown")},
    )

    assert upload.status_code == 201
    source = upload.json()
    assert source["name"] == "Ada resume"
    assert source["original_filename"] == "resume.md"
    assert source["extension"] == ".md"
    assert source["kind"] == "resume"
    assert source["status"] == "ready"
    assert "analytical engine" in source["preview_text"]
    assert source["char_count"] == len(content.strip())

    source_id = source["id"]

    listing = client.get("/api/v1/data-sources")
    assert listing.status_code == 200
    assert listing.json()["total"] >= 1
    assert any(item["id"] == source_id for item in listing.json()["items"])

    activity = client.get("/api/v1/activity").json()["items"]
    assert activity[0]["event_type"] == "source.uploaded"
    assert activity[0]["metadata"]["source_id"] == source_id

    detail = client.get(f"/api/v1/data-sources/{source_id}")
    assert detail.status_code == 200
    assert detail.json()["preview_text"] == content.strip()

    download = client.get(f"/api/v1/data-sources/{source_id}/download")
    assert download.status_code == 200
    assert download.content == content.encode()
    assert "resume.md" in download.headers["content-disposition"]

    delete = client.delete(f"/api/v1/data-sources/{source_id}")
    assert delete.status_code == 204
    assert client.get(f"/api/v1/data-sources/{source_id}").status_code == 404
    assert client.get(f"/api/v1/data-sources/{source_id}/download").status_code == 404

    latest = client.get("/api/v1/activity").json()["items"][0]
    assert latest["event_type"] == "source.deleted"


def test_data_source_validation() -> None:
    unsupported = client.post(
        "/api/v1/data-sources",
        files={"file": ("malware.exe", b"hello", "application/octet-stream")},
    )
    assert unsupported.status_code == 415

    empty = client.post(
        "/api/v1/data-sources",
        files={"file": ("empty.txt", b"", "text/plain")},
    )
    assert empty.status_code == 400


def test_categories_category_fields_and_source_linking() -> None:
    upload = client.post(
        "/api/v1/data-sources",
        data={"name": "Portfolio notes"},
        files={"file": ("portfolio.md", b"# Portfolio\n\nGitHub: ada\n", "text/markdown")},
    )
    assert upload.status_code == 201
    source_id = upload.json()["id"]

    created = client.post(
        "/api/v1/categories",
        json={"name": "Job application", "description": "Fields for job applications"},
    )
    assert created.status_code == 201
    category = created.json()
    category_id = category["id"]
    assert category["name"] == "Job application"
    assert category["description"] == "Fields for job applications"
    assert category["field_count"] == 0
    assert category["fields"] == []

    duplicate = client.post("/api/v1/categories", json={"name": "job application"})
    assert duplicate.status_code == 422

    listed = client.get("/api/v1/categories")
    assert listed.status_code == 200
    assert any(item["id"] == category_id for item in listed.json()["items"])

    invalid_source = client.post(
        f"/api/v1/categories/{category_id}/fields",
        json={"label": "Orphan", "value": "x", "type": "text", "source_id": "missing"},
    )
    assert invalid_source.status_code == 422

    added = client.post(
        f"/api/v1/categories/{category_id}/fields",
        json={
            "label": "GitHub handle",
            "value": "ada",
            "type": "text",
            "source_id": source_id,
        },
    )
    assert added.status_code == 201
    detail = added.json()
    field = detail["fields"][0]
    key = field["key"]
    assert key == "github_handle"
    assert field["label"] == "GitHub handle"
    assert field["value"] == "ada"
    assert field["type"] == "text"
    assert field["source_id"] == source_id
    assert field["source_name"] == "Portfolio notes"
    assert detail["field_count"] == 1

    source_detail = client.get(f"/api/v1/data-sources/{source_id}").json()
    assert source_detail["linked_fields"] == ["GitHub handle"]

    fill_fields = [
        {
            "id": "af-0",
            "tag": "input",
            "type": "text",
            "name": "githubHandle",
            "label": "GitHub handle",
        },
        {
            "id": "af-1",
            "tag": "input",
            "type": "email",
            "name": "email",
            "label": "Email",
        },
    ]

    fill_profile_only = client.post(
        "/api/v1/fill",
        json={"url": "https://example.com/apply", "title": "Apply", "fields": fill_fields},
    )
    assert fill_profile_only.status_code == 200
    assert [fill["matchedKey"] for fill in fill_profile_only.json()["fills"]] == ["email"]

    fill_with_category = client.post(
        "/api/v1/fill",
        json={
            "url": "https://example.com/apply",
            "title": "Apply",
            "categoryId": category_id,
            "fields": fill_fields,
        },
    )
    assert fill_with_category.status_code == 200
    assert fill_with_category.json()["fills"] == [
        {
            "id": "af-0",
            "value": "ada",
            "matchedKey": key,
            "label": "GitHub handle",
            "fieldType": "text",
            "kind": "matched",
            "needsReview": False,
            "sourceId": source_id,
        },
        {
            "id": "af-1",
            "value": "ada@example.com",
            "matchedKey": "email",
            "label": "Email",
            "fieldType": "email",
            "kind": "matched",
            "needsReview": False,
        },
    ]

    renamed = client.patch(
        f"/api/v1/categories/{category_id}",
        json={"name": "Job applications", "description": "Updated description"},
    )
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Job applications"
    assert renamed.json()["description"] == "Updated description"

    second_category = client.post("/api/v1/categories", json={"name": "Visa application"})
    assert second_category.status_code == 201
    duplicate_rename = client.patch(
        f"/api/v1/categories/{second_category.json()['id']}",
        json={"name": "Job applications"},
    )
    assert duplicate_rename.status_code == 422
    assert client.delete(f"/api/v1/categories/{second_category.json()['id']}").status_code == 204

    patched = client.patch(
        f"/api/v1/categories/{category_id}/fields/{key}",
        json={
            "label": "Company",
            "value": "Category Co",
            "type": "text",
            "source_id": None,
        },
    )
    assert patched.status_code == 200
    updated_field = patched.json()["fields"][0]
    assert updated_field["label"] == "Company"
    assert updated_field["value"] == "Category Co"
    assert updated_field["source_id"] is None
    assert updated_field["source_name"] is None

    override_fill = client.post(
        "/api/v1/fill",
        json={
            "url": "https://example.com/apply",
            "title": "Apply",
            "categoryId": category_id,
            "fields": [
                {
                    "id": "af-0",
                    "tag": "input",
                    "type": "text",
                    "name": "company",
                    "label": "Company",
                }
            ],
        },
    )
    assert override_fill.status_code == 200
    assert override_fill.json()["fills"] == [
        {
            "id": "af-0",
            "value": "Category Co",
            "matchedKey": key,
            "label": "Company",
            "fieldType": "text",
            "kind": "matched",
            "needsReview": False,
        }
    ]

    relinked = client.patch(
        f"/api/v1/categories/{category_id}/fields/{key}",
        json={"source_id": source_id},
    )
    assert relinked.status_code == 200

    delete_source = client.delete(f"/api/v1/data-sources/{source_id}")
    assert delete_source.status_code == 204
    category_after_source_delete = client.get(f"/api/v1/categories/{category_id}").json()
    unlinked = category_after_source_delete["fields"][0]
    assert unlinked["source_id"] is None
    assert unlinked["source_name"] is None

    latest_activity = client.get("/api/v1/activity").json()["items"][0]
    assert latest_activity["event_type"] == "source.deleted"
    assert "Unlinked 1 field" in latest_activity["description"]

    missing_category_fill = client.post(
        "/api/v1/fill",
        json={"categoryId": "missing", "fields": fill_fields},
    )
    assert missing_category_fill.status_code == 404

    removed_field = client.delete(f"/api/v1/categories/{category_id}/fields/{key}")
    assert removed_field.status_code == 200
    assert removed_field.json()["fields"] == []
    assert client.delete(f"/api/v1/categories/{category_id}/fields/{key}").status_code == 404

    deleted_category = client.delete(f"/api/v1/categories/{category_id}")
    assert deleted_category.status_code == 204
    assert client.get(f"/api/v1/categories/{category_id}").status_code == 404


def test_category_delete_removes_fields() -> None:
    created = client.post("/api/v1/categories", json={"name": "Tax filing"})
    assert created.status_code == 201
    category_id = created.json()["id"]

    added = client.post(
        f"/api/v1/categories/{category_id}/fields",
        json={"label": "Tax ID", "value": "TAX-123", "type": "text"},
    )
    assert added.status_code == 201

    deleted = client.delete(f"/api/v1/categories/{category_id}")
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/categories/{category_id}").status_code == 404
    latest = client.get("/api/v1/activity").json()["items"][0]
    assert latest["event_type"] == "category.deleted"
    assert latest["metadata"]["field_count"] == 1


def test_docx_upload_extracts_text() -> None:
    document = Document()
    document.add_paragraph("Jordan Example")
    document.add_paragraph("Product designer based in Berlin.")
    buffer = BytesIO()
    document.save(buffer)

    upload = client.post(
        "/api/v1/data-sources",
        files={
            "file": (
                "jordan-cv.docx",
                buffer.getvalue(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )

    assert upload.status_code == 201
    source = upload.json()
    assert source["kind"] == "resume"
    assert "Product designer based in Berlin." in source["preview_text"]

    assert client.delete(f"/api/v1/data-sources/{source['id']}").status_code == 204


def test_overview_reflects_workspace_state() -> None:
    response = client.get("/api/v1/overview")

    assert response.status_code == 200
    payload = response.json()
    stats = payload["stats"]
    assert stats["profile_total"] == 13
    assert stats["profile_filled"] >= 12
    assert stats["activity_events"] >= 1
    assert stats["data_sources"] >= 0
    assert stats["categories"] >= 0
    assert len(payload["recent_activity"]) <= 6
