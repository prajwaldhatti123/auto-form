from __future__ import annotations

import json
from pathlib import Path

from auto_form.main import app

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "contracts" / "openapi.json"


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(app.openapi(), indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
