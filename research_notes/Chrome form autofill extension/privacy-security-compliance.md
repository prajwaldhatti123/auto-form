# Privacy, Security, Legal/Compliance, and Trust Requirements for a Form-Filling Chrome Extension + Companion App

*Research notes current as of 21 December 2026. This is research, not legal advice. Laws, store policies, and site terms change; have counsel and a Chrome Web Store policy review before launch.*

**Product assumption:** a Chrome/Chromium extension plus a local companion app that stores resumes, cover letters, work history, demographics/EEO answers, and preferences, and fills third-party job-application, admission, and similar forms with a human in the loop. The extension must be privacy-first, minimize data movement, and never silently submit.

---

## 1. Chrome Web Store policy constraints

### Takeaway
The extension must have one narrow, clearly disclosed purpose (filling forms from the user's own data with review), request the narrowest permissions possible, disclose all user-data handling even when it is local, comply with Limited Use (no sale, ads, brokers, or unrelated use), and keep all executable logic inside the submitted package. Broad host permissions and native-app dependencies are the main review risks.

### Cited Findings

- **Single purpose is mandatory.** "An extension must have a single purpose that is narrow and easy to understand. Don't create an extension that requires users to accept bundles of unrelated functionality." A compliant purpose can be a narrow subject area (e.g., job-application forms) with related functions, or a narrow browser function; unrelated features must ship as separate extensions. [Chrome Web Store Quality Guidelines](https://developer.chrome.com/docs/webstore/program-policies/quality-guidelines)
- **Excessive permissions are treated as unrelated functionality.** "Excessive permissions unrelated to your extension's single purpose will be viewed as enabling unrelated functionalities, resulting in a policy violation." [Quality Guidelines FAQ](https://developer.chrome.com/docs/webstore/program-policies/quality-guidelines-faq)
- **Do not ship a launcher-only extension.** CWS policies prohibit an extension whose single purpose is "installing or launching another app, theme, webpage, or extension." The extension must deliver the form-filling value itself; the companion app can be an optional supporting component, not the reason the extension exists. [Chrome Web Store Program Policies (single-page)](https://developer.chrome.com/docs/webstore/program-policies/policies)
- **Minimum permissions.** Developers must request "the narrowest permissions necessary" and, where multiple permissions could implement a feature, choose the one with the least access. "Future proofing" is explicitly prohibited, and the policy applies to optional permissions as well. [Use of Permissions](https://developer.chrome.com/docs/webstore/program-policies/permissions); [User Data FAQ](https://developer.chrome.com/docs/webstore/program-policies/user-data-faq)
- **Permission warnings and updates.** Adding a permission that triggers a warning disables the extension until the user accepts it. `activeTab` does not display a warning and grants temporary host access to the current site; optional permissions requested at runtime are recommended. [Permission warnings](https://developer.chrome.com/docs/extensions/develop/concepts/permission-warnings)
- **"User data" is broad.** It includes PII (name, address, email, government IDs, driver's license, account numbers), financial/payment data, health data, authentication information (logins, passwords, cookies), website content and resources, **form data**, browsing activity, personal communications, and user-generated content. [User Data FAQ §4](https://developer.chrome.com/docs/webstore/program-policies/user-data-faq)
- **A privacy policy is required even for local-only processing.** CWS requires a privacy policy for any product that handles user data, including data processed or stored only on the user's device and never transmitted. The policy must describe collection, use, and sharing. [User Data FAQ §3, §6, §14](https://developer.chrome.com/docs/webstore/program-policies/user-data-faq)
- **Dashboard disclosures are mandatory and enforced.** The Developer Dashboard "Privacy practices" tab requires data-collection disclosures and a Limited Use certification before publishing or updating. Inconsistencies between the dashboard, the privacy policy, and actual behavior can suspend all of the publisher's items, deactivate the existing user base, and ban the publisher entity. [User Data FAQ, "Simplifying privacy practices"](https://developer.chrome.com/docs/webstore/program-policies/user-data-faq)
- **Prominent disclosure before installation.** The product must describe the types of user data collected and how they will be used, and obtain the user's affirmative and informed consent through a specific action in the product UI **before** collecting or handling the data. The disclosure cannot live only in a privacy policy or terms of service, and disclosures in the CWS listing do not satisfy it. Changes in data practices after installation must also be prominently disclosed. [User Data FAQ §10](https://developer.chrome.com/docs/webstore/program-policies/user-data-faq); [Disclosure Requirements](https://developer.chrome.com/docs/webstore/program-policies/disclosure-requirements)
- **Limited Use restrictions.** Data may only be collected, used, or transmitted as necessary for the disclosed single purpose. Prohibited: sale of user data; transfer to advertising platforms, data brokers, or information resellers; personalized/retargeted/interest-based advertising; use to determine credit-worthiness or for lending; and human reading of user data except with the user's explicit consent for specific data, for security/abuse investigation, to comply with law, or in aggregated/anonymized form for internal operations. Transfers are allowed only to provide/improve the single purpose, comply with law, protect against fraud/abuse, or in a merger/acquisition with explicit prior consent. [Limited Use](https://developer.chrome.com/docs/webstore/program-policies/limited-use)
- **Limited Use statement.** The developer must publish an affirmative statement on its website (e.g., in the privacy policy) that its use of information received from Google APIs adheres to the Chrome Web Store User Data Policy, including the Limited Use requirements. [Limited Use §6](https://developer.chrome.com/docs/webstore/program-policies/limited-use)
- **Remote code is banned in Manifest V3.** The full functionality of the extension must be discernible from the submitted code. Prohibited examples include a `<script>` tag pointing outside the package, `eval()` or other execution of a string fetched from a remote source, and building an interpreter to run commands fetched remotely. Remote config, feature flags, images, and server-side operations are allowed only if **no logic** is fetched. The only documented remote-execution exceptions are the Debugger API and the User Scripts API; sandboxed/isolated contexts are exempt from the remote-code ban but remain subject to user-data rules. [Additional Requirements for Manifest V3](https://developer.chrome.com/docs/webstore/program-policies/mv3-requirements)
- **Deceptive or unexpected behavior is prohibited.** Products may not deceive or mislead users, misrepresent functionality, or include non-obvious functionality that does not serve the primary purpose. Changes to device settings require user knowledge and consent and must be easily reversible. [Misleading or Unexpected Behavior](https://developer.chrome.com/docs/webstore/program-policies/unexpected-behavior)
- **Authentication data cannot be publicly disclosed.** CWS explicitly prohibits publicly disclosing authentication, payment, or financial information. [User Data FAQ §11](https://developer.chrome.com/docs/webstore/program-policies/user-data-faq)
- **No dedicated "autofill" policy section was found.** As of December 2026, the Developer Program Policies do not contain a separate autofill policy. Form data is expressly "user data," and broad host access plus programmatic form manipulation is reviewed under the single-purpose, permissions, user-data, and unexpected-behavior policies. Treat this as a gap to confirm with CWS support. [Program Policies index](https://developer.chrome.com/docs/webstore/program-policies); [User Data FAQ §4](https://developer.chrome.com/docs/webstore/program-policies/user-data-faq)
- **Broad host permissions are a documented review pitfall.** The review process states that patterns like `*://*/*`, `https://*/*`, and `<all_urls>` give extensive access and increase review time, especially combined with other permissions. "Sensitive execution permissions" (e.g., `tabs`, `downloads`, `cookies`, `webRequest`), new developers/extensions, significant code changes, and large or hard-to-review code also increase scrutiny. Obfuscation is disallowed; minification is allowed but can slow review. [Chrome Web Store review process](https://developer.chrome.com/docs/webstore/review-process)
- **Local companion app: disclosure yes, policy encryption no.** CWS requires disclosure of local processing/storage, but the User Data FAQ states that the secure-handling/encryption requirement "does not apply to transmissions between a Chrome extension or app and a native program on the same computer." That is a policy floor, not a security recommendation. [User Data FAQ §3, §16](https://developer.chrome.com/docs/webstore/program-policies/user-data-faq)
- **Cloud transfers.** Any cloud sync or server-side processing must fit the Limited Use purpose, be disclosed in the privacy policy and dashboard, and use modern cryptography in transit; the FAQ also states stored data should use strong encryption such as AES or RSA. [User Data FAQ §8–9](https://developer.chrome.com/docs/webstore/program-policies/user-data-faq); [Limited Use](https://developer.chrome.com/docs/webstore/program-policies/limited-use)

### Inferences

- Frame the single purpose narrowly: "Fill job, admission, and similar forms from the user's own stored data, with review before submission." Do not bundle job search, resume scoring, auto-apply, ad blocking, couponing, or browsing analytics; those invite a single-purpose or Limited Use violation.
- Keep the **form-field mapping and fill logic inside the extension package**. A companion app that stores and encrypts data is defensible; a companion app that contains the core mapping engine could look like external logic under the MV3 "full functionality" requirement and complicate review. If native code is essential, make the extension independently useful and disclose the dependency.
- Prefer `activeTab` plus runtime `optional_host_permissions` requested on a user gesture, scoped to the current origin. Avoid `<all_urls>` in the manifest. If broad access is unavoidable for multi-page ATS flows, expect longer review, and prepare a permission justification, a demo video, and a clear in-product explanation.
- Treat extension→companion-app transfer as a disclosed data flow even though CWS does not require encryption for same-computer native messaging. Users and reviewers will expect the disclosure; regulators will treat it as processing.
- Do not put API keys, prompts that encode business logic, or field-mapping rules in remote config. Remote config may set feature flags or thresholds, but the logic must be in the package.
- Make the extension useful without the companion app (e.g., manual fill and review, clipboard assist) so it is not a "launcher" for another app.

### Gaps

- No autofill-specific CWS policy was located; confirm the exact review treatment with Chrome Web Store developer support before building the submission narrative.
- It is unclear how reviewers will apply the MV3 "full functionality" rule to a native companion app that performs encryption/storage. This is a policy-risk judgment, not a settled rule.
- Review times and outcomes are discretionary and change; the review-process page is guidance, not a compliance guarantee.

---

## 2. Extension security best practices

### Takeaway
Treat the web page, the content script, and every message as hostile. Keep PII and privileged operations in the service worker or companion app, never in the page DOM or content script. Use a strict CSP, no remote code, validated message senders, a stable extension ID, and a hardened native-messaging/local-IPC boundary. Secure the update and dependency supply chain.

### Cited Findings

- **Least privilege and minimal manifest.** Request only APIs and host patterns the extension depends on; unnecessary manifest keys and permissions increase attack surface. Restrict `externally_connectable` to trusted IDs/origins and keep `web_accessible_resources` to a minimum. [Chrome extension security best practices](https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure)
- **Never use HTTP.** Assume HTTP traffic is eavesdropped or modified; use HTTPS. [Security best practices](https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure)
- **Explicit CSP.** Use `content_security_policy.extension_pages` such as `default-src 'self'`; Manifest V3 enforces a minimum CSP even if the manifest omits one. Do not weaken it with remote script sources. [Security best practices](https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure); [OWASP Browser Extension Vulnerabilities Cheat Sheet §8](https://cheatsheetseries.owasp.org/cheatsheets/Browser_Extension_Vulnerabilities_Cheat_Sheet.html)
- **Avoid `innerHTML` and `document.write()`.** Build DOM nodes and use `innerText`/`textContent` to avoid script injection. [Security best practices](https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure)
- **Content scripts are not trustworthy.** They share a renderer process with the page, can be manipulated by a hostile page (including DOM clobbering/named items), are exposed to side-channel attacks such as Spectre, and can be taken over if the renderer is compromised. Assume messages from a content script may be attacker-crafted, and assume any data sent to a content script may leak to the page. Do sensitive operations in the service worker and do not send secrets, cross-origin data, or browsing history to content scripts. [Security best practices](https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure)
- **Validate senders and sanitize inputs.** Check `sender.id`, `sender.url`, or `sender.origin`; only register `runtime.onMessageExternal` if external communication is expected; allow-list actions and parameters. [Security best practices](https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure); [OWASP §13](https://cheatsheetseries.owasp.org/cheatsheets/Browser_Extension_Vulnerabilities_Cheat_Sheet.html)
- **Native messaging is a privileged boundary.** The native host manifest lists exact `allowed_origins` (no wildcards). Content scripts cannot call native messaging directly; they must go through the service worker. Chrome warns that the service worker must validate `sender.origin`/`sender.url` and sanitize payloads before forwarding to the native host. Message size limits are 1 MB from host to Chrome and 64 MiB from Chrome to host. [Native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- **Stable extension ID.** Use the manifest `"key"` field to keep a consistent ID across development and production. A stable ID is needed for native-messaging `allowed_origins`, server-side origin allow-lists, and `web_accessible_resources` consumers. [Manifest "key"](https://developer.chrome.com/docs/extensions/reference/manifest/key)
- **Do not render PII into the page DOM.** OWASP documents DOM-based data skimming: any sensitive data rendered into the page DOM is readable by the page's scripts, even via frameworks. Use extension-controlled UI (popup, options page, side panel) instead. Shadow DOM is not a sufficient safeguard: open shadow roots are queryable, and other extensions can pierce closed shadow roots. [OWASP §11](https://cheatsheetseries.owasp.org/cheatsheets/Browser_Extension_Vulnerabilities_Cheat_Sheet.html)
- **Main-world execution is dangerous.** If the extension injects scripts into the page's main world and handles PII there, prototype pollution/overridden built-ins can exfiltrate the data. Do not pass sensitive data through `window.postMessage` or main-world APIs. [OWASP §12](https://cheatsheetseries.owasp.org/cheatsheets/Browser_Extension_Vulnerabilities_Cheat_Sheet.html)
- **Extension storage is not encrypted.** OWASP notes that extension storage is not encrypted; `chrome.storage.session` keeps data in memory and is not exposed to content scripts by default. Use it only for ephemeral state, not durable PII. [OWASP §9](https://cheatsheetseries.owasp.org/cheatsheets/Browser_Extension_Vulnerabilities_Cheat_Sheet.html); [chrome.storage API](https://developer.chrome.com/docs/extensions/reference/api/storage)
- **Supply chain and developer account.** Protect the publisher account with 2FA, preferably a security key; use least-privilege publisher roles. Audit dependencies (`npm audit`, OWASP Dependency-Check), prefer maintained libraries, and avoid obfuscation (which is also a CWS policy violation). [Security best practices](https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure); [OWASP §7](https://cheatsheetseries.owasp.org/cheatsheets/Browser_Extension_Vulnerabilities_Cheat_Sheet.html); [CWS review process](https://developer.chrome.com/docs/webstore/review-process)
- **OS-backed key storage for the companion app.** Electron's `safeStorage` uses macOS Keychain, Windows DPAPI, or Linux KWallet/libsecret. Critical pitfall: on Linux without a secret store, the fallback `basic_text` backend encrypts with a hardcoded plaintext password, i.e., effectively unprotected. macOS also requires consistent code signing for Keychain behavior across updates. The async API supports key rotation (`shouldReEncrypt`). [Electron safeStorage](https://www.electronjs.org/docs/latest/api/safe-storage)
- **Encrypted local database.** SQLCipher provides full database encryption for SQLite with AES-256 and a tamper-resistant design. Use it (or an equivalent audited store) for the companion app's durable PII, with the key protected by the OS keychain. [SQLCipher](https://www.zetetic.net/sqlcipher/)
- **OWASP ASVS as the verification baseline.** Use the OWASP Application Security Verification Standard for authentication, session management, access control, cryptography, and communications requirements. [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/)

### Inferences

- Threat model at least: malicious/compromised web page; compromised renderer; malicious extension or dependency; local attacker on the same machine; compromised developer account pushing an update; support/insider access; lost/stolen device; network attacker; malicious local process hitting the companion app's IPC endpoint.
- Prefer **native messaging** over a localhost HTTP server for extension↔app communication: it avoids opening a network port, and Chrome enforces `allowed_origins`. If HTTP is unavoidable, bind to `127.0.0.1` only, use a random port or a per-install bearer token stored in the OS keychain, validate `Origin` and `Host` (DNS-rebinding defense), disallow wildcard CORS, require a pairing step, and rate-limit.
- Send only the minimum field values needed for the current fill, one field at a time where possible, and clear them from content-script memory immediately after use. Do not send the entire profile to the page.
- Keep the review/confirmation UI in an extension page or side panel, not injected into the page. This also reduces the chance that a site's anti-bot or anti-overlay logic flags the extension.
- Treat `web_accessible_resources` as both an attack surface and a fingerprinting signal; expose only what is strictly required, scoped to specific matches.
- For the native app: code-sign and notarize macOS builds, Authenticode-sign Windows builds, sign auto-update metadata, verify signatures before applying updates, and ship a software bill of materials (SBOM).
- Pin CI dependencies and GitHub Actions by commit SHA; require review for manifest/permission changes; keep an audit trail of who can publish.

### Gaps

- Chrome does not prescribe a specific local-IPC authentication scheme; the localhost hardening above is security inference, not a Chrome requirement.
- OWASP's browser-extension cheat sheet is a good baseline but not a complete certification standard for a native companion app.
- Electron `safeStorage` semantics vary by Linux desktop environment; test the actual fallback on each supported distro.

---

## 3. PII and security controls

### Takeaway
Classify data by sensitivity, keep the highest-risk categories local by default, encrypt at rest with keys in the OS keychain, authenticate all local IPC, redact logs, minimize retention, and treat EEO/demographic data and free-text resumes as special-category/high-risk. Build deletion, export, and incident response as product features, not afterthoughts.

### Cited Findings

- **Sensitive categories under GDPR.** Article 9 prohibits processing personal data revealing racial or ethnic origin, political opinions, religious or philosophical beliefs, trade-union membership, genetic data, biometric data used to uniquely identify a person, health data, and sex life or sexual orientation, unless a listed condition applies. [GDPR Art. 9](https://gdpr-info.eu/art-9-gdpr/)
- **Two-part test for special-category data.** Controllers must identify both an Article 6 lawful basis and a separate Article 9 condition; the conditions are narrowly drawn, and "necessary" means targeted and proportionate, not merely useful. [ICO: What are the rules on special category data?](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/lawful-basis/special-category-data/what-are-the-rules-on-special-category-data/); [ICO Article 9 guidance tool](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/lawful-basis/guidance-tool-article-9-conditions-for-processing-special-category-data/)
- **Explicit consent is one Article 9 condition.** Article 9(2)(a) permits processing with the data subject's explicit consent for specified purposes, unless EU/Member State law says the prohibition cannot be lifted by consent. The employment condition in Art. 9(2)(b) requires authorization by law or a collective agreement; it is not a general "recruitment" exemption. [GDPR Art. 9(2)](https://gdpr-info.eu/art-9-gdpr/)
- **CCPA/CPRA "sensitive personal information."** California's definition includes government identifiers such as SSN; account log-in, financial account, debit/credit card with security code, password, or credentials; precise geolocation; contents of mail, email, and text messages; genetic data; biometric information processed to identify a consumer; health, sex life, or sexual orientation; and racial/ethnic origin, religious or philosophical beliefs, or union membership. Consumers have a right to limit use and disclosure of sensitive personal information. [California OAG: CCPA](https://oag.ca.gov/privacy/ccpa)
- **Encryption at rest.** SQLCipher encrypts the full SQLite database with AES-256 and a tamper-resistant design; the key must be protected separately from the ciphertext. [SQLCipher](https://www.zetetic.net/sqlcipher/); [OWASP Secrets Management §7.3](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
- **OS keychain semantics.** macOS Keychain protects keys from other apps/users subject to user override; Windows DPAPI typically protects from other users but not other apps in the same user session; Linux uses KWallet/libsecret, with a `basic_text` fallback that is not real protection. [Electron safeStorage](https://www.electronjs.org/docs/latest/api/safe-storage)
- **Secrets management.** Do not store keys next to the data they encrypt (except wrapped/envelope keys); use least-privilege access, rotation, auditing, and TLS everywhere; never hardcode secrets. [OWASP Secrets Management](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
- **Logging.** Logs must not contain passwords, session tokens, PII, or other sensitive data; use structured logging and redaction. [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)
- **Retention and erasure.** GDPR requires storage limitation and gives a right to erasure; DPDP requires erasure when the purpose is no longer served (subject to legal retention). [GDPR Art. 5](https://gdpr-info.eu/art-5-gdpr/); [GDPR Art. 17](https://gdpr-info.eu/art-17-gdpr/); [DPDP Rules 2025 index, Rule 8](https://www.dpdpa.in/dpdpa_rules_2025/Rule_0.htm)
- **Access control and human reading.** CWS Limited Use prohibits humans from reading user data except with explicit consent for specific data, for security, for law, or in aggregate/anonymized form. [Limited Use](https://developer.chrome.com/docs/webstore/program-policies/limited-use)
- **Breach response.** GDPR requires notification to the supervisory authority without undue delay and, where feasible, within 72 hours of awareness (Art. 33), and communication to data subjects where there is high risk (Art. 34). [GDPR Art. 33](https://gdpr-info.eu/art-33-gdpr/); [GDPR Art. 34](https://gdpr-info.eu/art-34-gdpr/)
- **India breach and security duties.** The DPDP Rules 2025 prescribe reasonable security safeguards (Rule 6) and intimation of personal-data breaches (Rule 7), with most substantive rules commencing 18 months after publication. [DPDP Rules 2025](https://www.dpdpa.in/dpdpa_rules_2025/Rule_0.htm); [MeitY DPDP Rules 2025 page](https://www.meity.gov.in/documents/act-and-policies/digital-personal-data-protection-rules-2025-gDOxUjMtQWa?hl=en-US)
- **CCPA breach exposure.** California consumers can sue for a data breach involving nonencrypted, nonredacted personal information where the business failed to maintain reasonable security, with statutory damages up to $750 per incident. [California OAG: CCPA](https://oag.ca.gov/privacy/ccpa)

### Inferences

- Use a four-tier classification:
  - **Tier 0 — public/preference data:** job titles, target roles, preferred locations, cover-letter templates. Low risk.
  - **Tier 1 — contact/identity:** name, email, phone, address, links. Encrypt at rest; redact in logs.
  - **Tier 2 — high-risk identifiers:** SSN, passport, driver's license, date of birth, financial/account data, immigration/work-authorization details. Do not store by default; require per-use confirmation; mask in UI; never log.
  - **Tier 3 — special category/sensitive:** race/ethnicity, religion, disability/health, veteran status, sexual orientation, gender identity, union membership, genetic/biometric data, criminal history, and free-text content that reveals any of these. Separate store, explicit opt-in, strict access, no inference.
- **Resumes are not "safe" just because they are documents.** Free-text resumes and cover letters routinely reveal nationality, religion, health/disability, family status, photos, caste, or political activity. Classify parsed resume content as potentially Tier 3, minimize extraction, and do not build inferred demographic profiles.
- **EEO/demographic answers:** make them opt-in, separately encrypted, never pre-filled by default, and always include "prefer not to say." Do not infer race/ethnicity, disability, or veteran status from name, photo, address, school, or language. In India, admission forms may collect caste/category, income, domicile, and religion; treat these as high-risk even though DPDP does not use the GDPR "special category" label.
- **Encryption design:** SQLCipher database with a random per-user data key; wrap that key with an OS-keychain-held key (envelope encryption); rotate on demand; do not store the key in the same file or in `chrome.storage`. Use AES-256-GCM for application-level encryption where needed. If a user passphrase is offered, derive the key with a memory-hard KDF (e.g., Argon2id) and document recovery trade-offs.
- **Transport:** TLS 1.2+ (prefer 1.3), certificate validation, no HTTP, no pinning that breaks normal rotation unless the threat model justifies it.
- **Local IPC:** authenticate every request; do not rely on "it's localhost" as authentication. Any local process can reach a loopback port.
- **Logging:** log event types and field identifiers, not values. For auditability, store a salted hash of the value plus the source (profile/resume/manual) so you can prove what was filled without retaining the PII. Redact crash reports and analytics; make telemetry opt-in and aggregate.
- **Retention:** define a schedule (e.g., active profile data until deletion; fill audit logs 90 days; backups 30 days). Delete on user request and on uninstall with explicit confirmation, and propagate deletion to backups. Provide a "delete everything" button and a verifiable deletion receipt.
- **Backups:** encrypt with the same classification and access controls; test restore; do not let backups become an unmanaged copy of EEO/SSN data.
- **Incident response:** maintain a runbook covering detection, containment, key rotation, forensic preservation, regulatory notification (GDPR 72 hours; DPDP "without delay" per the Rules; US state breach laws), user notification, and post-incident review. Pre-draft notification templates and a status page.
- **Memory hygiene:** minimize the lifetime of decrypted PII; avoid keeping it in service-worker globals; clear clipboard after use. JavaScript strings cannot be reliably zeroized, so reduce copies rather than claiming secure erasure.
- **Support access:** no support engineer should be able to read a user's resume/EEO data without explicit, specific, logged consent. Prefer user-initiated diagnostic exports with redaction.

### Gaps

- There is no authoritative standard specifically for "local-only" privacy claims; counsel should review marketing language such as "never leaves your device."
- Whether a resume photo is "biometric data" depends on whether it is used to uniquely identify a person; do not assume.
- The DPDP Rules' detailed security-safeguard content was not fully reviewed beyond the Rule index and commencement dates; verify the gazette text and any subsequent corrigenda.

---

## 4. Legal and compliance

### Takeaway
Assume GDPR applies if you have EU/EEA users, DPDP applies if you offer services in India, and CCPA/CPRA applies if you meet California's thresholds. Map controller/processor roles, use contract or explicit consent (plus an Article 9 condition for EEO data), honor data-subject rights, sign DPAs, and respect target-site terms. Local processing reduces transfer risk but does not remove legal duties. **This is not legal advice.**

### Cited Findings

- **GDPR territorial scope.** GDPR applies to processing in the context of an establishment in the EU and to offering goods/services to, or monitoring, data subjects in the EU, regardless of where the controller is established. [GDPR Art. 3](https://gdpr-info.eu/art-3-gdpr/)
- **Controller and processor.** A controller determines the purposes and means of processing; a processor processes personal data on behalf of the controller. Processors must be bound by a written contract (Art. 28) with instructions, confidentiality, security, sub-processor controls, assistance, deletion/return, and audit rights. [GDPR Art. 4](https://gdpr-info.eu/art-4-gdpr/); [GDPR Art. 28](https://gdpr-info.eu/art-28-gdpr/)
- **Lawful basis.** Processing needs an Article 6 basis: consent, contract, legal obligation, vital interests, public task, or legitimate interests. Consent must be freely given, specific, informed, and unambiguous, and easy to withdraw. [GDPR Art. 6](https://gdpr-info.eu/art-6-gdpr/); [GDPR Art. 7](https://gdpr-info.eu/art-7-gdpr/)
- **Special-category condition.** For EEO/demographic data, an Article 6 basis alone is insufficient; an Article 9 condition is also required, most plausibly explicit consent for a consumer tool. [GDPR Art. 9](https://gdpr-info.eu/art-9-gdpr/); [ICO special category guidance](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/lawful-basis/special-category-data/what-are-the-rules-on-special-category-data/)
- **Data-subject rights.** Access, rectification, erasure, restriction, portability, object, and rights related to automated decision-making; controllers must respond within one month, extendable by two months for complex requests. [GDPR Art. 12–22](https://gdpr-info.eu/chapter-3/)
- **Privacy by design and DPIA.** Data protection by design/default is required (Art. 25), and a DPIA is required for processing likely to result in high risk, especially large-scale special-category processing (Art. 35). [GDPR Art. 25](https://gdpr-info.eu/art-25-gdpr/); [GDPR Art. 35](https://gdpr-info.eu/art-35-gdpr/)
- **Security and breach.** Risk-appropriate technical and organizational measures, including encryption, confidentiality/integrity/availability/resilience, and regular testing (Art. 32); breach notification within 72 hours (Art. 33). [GDPR Art. 32](https://gdpr-info.eu/art-32-gdpr/); [GDPR Art. 33](https://gdpr-info.eu/art-33-gdpr/)
- **India DPDP Act 2023 and Rules 2025.** The Digital Personal Data Protection Rules, 2025 were notified as G.S.R. 846(E) on 13 November 2025. Rules 1, 2, and 17–21 commenced on publication; Rule 4 (Consent Manager registration) one year later; Rules 3, 5–16, 22, and 23 eighteen months after publication (i.e., mid-May 2027). The Rules cover notice, consent, security safeguards, breach intimation, retention/erasure, data-principal rights, cross-border transfer, and Significant Data Fiduciary obligations. [MeitY DPDP Rules 2025](https://www.meity.gov.in/documents/act-and-policies/digital-personal-data-protection-rules-2025-gDOxUjMtQWa?hl=en-US); [DPDP Rules 2025 text and commencement table](https://www.dpdpa.in/dpdpa_rules_2025/Rule_0.htm)
- **DPDP phased enforcement.** As of December 2026, the substantive operational rules (notice, security, breach, retention, rights) are not yet fully in force; plan for the May 2027 deadline and monitor the Data Protection Board's implementation. [DPDP Rules 2025, Rule 1](https://www.dpdpa.in/dpdpa_rules_2025/Rule_0.htm)
- **DPDP children's data.** The Act/Rules require verifiable parental consent for processing children's personal data, with limited exemptions; admission forms can involve minors, so age-gating and parental-consent flows may be required. [DPDP Rules 2025 index, Rules 10–12](https://www.dpdpa.in/dpdpa_rules_2025/Rule_0.htm)
- **CCPA/CPRA scope and rights.** The CCPA applies to for-profit businesses doing business in California that meet one of: over $25 million gross annual revenue; buying/selling/sharing personal information of 100,000+ California consumers/households; or deriving 50%+ of annual revenue from selling California residents' personal information. Rights include know, delete, correct, opt out of sale/sharing, limit use of sensitive PI, and non-discrimination. [California OAG: CCPA](https://oag.ca.gov/privacy/ccpa)
- **CCPA service providers.** Service providers are contractually restricted and are not required to act on consumer requests directly; the business remains responsible. [California OAG: CCPA](https://oag.ca.gov/privacy/ccpa)
- **Other US state laws.** A growing patchwork of comprehensive state privacy laws (e.g., Virginia, Colorado, Connecticut, Texas, Oregon) grants similar rights and imposes contract, assessment, and opt-in requirements for sensitive data. Check each state where you meet the applicability thresholds. [California OAG: CCPA](https://oag.ca.gov/privacy/ccpa) (for the California baseline; other states require separate review)
- **Target-site terms matter.** LinkedIn's User Agreement prohibits using software, scripts, robots, browser plugins, or other automated means to scrape/copy the Services; overriding or bypassing security features, access controls, or use limits; using bots or unauthorized automated methods to access the Services; and overlaying or modifying the Services or their appearance. It also prohibits sharing account credentials/cookies and allows LinkedIn to restrict, suspend, or terminate accounts for breach. [LinkedIn User Agreement §8.2](https://www.linkedin.com/legal/user-agreement)
- **Indeed explicitly prohibits third-party automation of its apply flow.** Indeed's Terms of Service state: "Use of any automation, scripting, or bots to automate the Indeed Apply process outside of Indeed's official vendors and tooling is prohibited." Indeed may also impose daily application limits and require email/phone verification. [Indeed Terms of Service §A.3 "Limits" (last updated Sept. 29, 2026)](https://www.indeed.com/legal)
- **Indeed's demographic-data terms illustrate the sensitivity.** Indeed describes optional demographic data (race/ethnicity, gender, age, LGBTQ+ community membership, disability status, arrest/conviction record) and employer voluntary self-identification questions, and says it may offer to share answers to pre-fill future applications. This is a concrete example of why EEO data needs separate consent, minimization, and a "prefer not to say" path. [Indeed Terms of Service §A.4 "Demographic Data"](https://www.indeed.com/legal)
- **Auto-submit and attestations.** Many applications require the user to certify that information is true, accept terms, consent to background checks, or confirm work authorization. Auto-checking or auto-submitting these can create a false attestation or bind the user to terms they did not review. This is a legal/product risk, not merely a UX issue. [LinkedIn User Agreement §2.2, §8.2](https://www.linkedin.com/legal/user-agreement) (general account/terms obligations; application attestations are site-specific)

### Inferences

- **Role map (typical consumer product):** the user is the controller of their own career data; the vendor is a processor when it stores/fills data solely on the user's instructions. The vendor is a controller for account data, billing, support, telemetry, and any product-improvement use. If the vendor trains models on resumes or uses data for its own purposes, it becomes a controller (or joint controller) for that processing and needs its own basis and disclosures.
- **Basis choice:** contract (Art. 6(1)(b)) for the core storage/fill service; explicit consent (Art. 6(1)(a) + Art. 9(2)(a)) for EEO/demographic data and optional cloud sync/analytics; legitimate interests only with a documented balancing test and robust safeguards.
- **Consent must be granular:** separate opt-ins for (a) storing EEO data, (b) cloud sync, (c) product analytics, (d) model improvement. Do not bundle. Make withdrawal as easy as consent.
- **Local processing advantage:** keeping data on-device supports minimization, avoids international transfers, and shrinks the breach surface. But GDPR still applies to processing on the device, and the household exemption is narrow; a commercial product should not rely on it.
- **DPIA before launch** if you process EEO data at scale, use cloud AI on resumes, or build profiles. Document the data map, necessity/proportionality, risks, and mitigations.
- **DPA and sub-processors:** publish a sub-processor list, sign DPAs with cloud/LLM/email vendors, and flow down equivalent obligations. If selling to employers/universities, offer a DPA and SCCs/UK IDTA as needed.
- **Rights operations:** build self-serve export (JSON/CSV) and deletion; verify identity proportionately; log requests; meet the one-month GDPR deadline and the DPDP/CCPA timelines. Provide a privacy contact and a complaint path.
- **Target-site compliance:** maintain a per-site allowlist/denylist and a "terms risk" review. Do not build bulk auto-apply, auto-messaging, scraping, or CAPTCHA solving. Rate-limit and require human action per application.
- **Never auto-submit.** Make the user click the site's own submit control after reviewing a diff. Do not auto-check attestations, terms, background-check consent, or demographic questions.
- **Product terms:** prohibit illegal use, require the user to have authority over the data they upload, prohibit use against sites that forbid automation, and reserve the right to suspend abusive accounts. This does not override site terms but sets expectations.
- **International transfers:** if cloud sync is offered, map data residency, use SCCs/adequacy mechanisms, and disclose the countries. Prefer regional storage or E2EE sync where feasible.
- **EU/UK representation:** if the vendor is outside the EU/UK but targets those users, consider Art. 27 representative and UK representative duties.

### Gaps

- Major ATS vendors' (Workday, Greenhouse, Lever, iCIMS, etc.) current terms were not reviewed here; obtain legal review before enabling those sites. Indeed's terms were reviewed and explicitly prohibit third-party automation of Indeed Apply.
- Whether programmatic form filling constitutes "access" exceeding authorization under computer-misuse laws (e.g., CFAA) is fact-specific and unsettled; get counsel.
- The DPDP Rules' detailed obligations and any 2026 amendments/corrigenda should be re-verified against the official gazette before launch.
- US state law applicability depends on revenue, consumer counts, and business model; this note only covers the California baseline.
- This is not legal advice.

---

## 5. Anti-bot and event authenticity

### Takeaway
Sites can distinguish scripted events from human ones (`isTrusted=false`), score behavior with reCAPTCHA v3/Turnstile/hCaptcha, and fingerprint extensions. Some sites go further and explicitly prohibit third-party automation of their apply flow (Indeed does). The only robust strategy is human-in-the-loop: the user initiates the fill, reviews it, solves any challenge, and clicks submit. Do not solve CAPTCHAs, do not bulk auto-apply, and do not pretend scripted events are human.

### Cited Findings

- **`isTrusted` semantics.** `Event.isTrusted` is `true` when the event was generated by the user agent (including user actions and programmatic methods such as `HTMLElement.focus()`), and `false` when dispatched via `EventTarget.dispatchEvent()`. A `click` fired through `HTMLElement.click()` sets `isTrusted` to `false`. [MDN: Event.isTrusted](https://developer.mozilla.org/en-US/docs/Web/API/Event/isTrusted)
- **reCAPTCHA v3 is score-based and frictionless.** It returns a score from 0.0 (likely bot) to 1.0 (likely human), learns from real traffic, and lets sites take variable action. Tokens expire after two minutes, and sites should verify the action name. Default threshold guidance is 0.5. [Google reCAPTCHA v3](https://developers.google.com/recaptcha/docs/v3)
- **Turnstile runs non-interactive challenges.** It uses proof-of-work, proof-of-space, web-API probing, browser-quirk detection, and human-behavior signals, then adapts difficulty; widget types include managed, non-interactive, and invisible. Cloudflare states it does not access, store, or transmit form entries or other page inputs. [Cloudflare Turnstile](https://developers.cloudflare.com/turnstile/)
- **hCaptcha issues single-use, short-lived tokens.** A successful challenge inserts an `h-captcha-response` token, verified server-side at `https://api.hcaptcha.com/siteverify`; tokens are single-use, expire after 120 seconds by default (`expired-input-response`), and Enterprise accounts can receive a risk `score`. [hCaptcha Developer Guide](https://docs.hcaptcha.com/)
- **Extensions are detectable.** Chrome warns that `web_accessible_resources` makes an extension detectable by websites and attackers; injected UI, DOM changes, extension-origin requests, and timing differences are additional signals. [Chrome security best practices](https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure)
- **LinkedIn prohibits automation.** LinkedIn's terms prohibit bots, scripts, robots, browser plugins, and other automated means to access the Services, scrape/copy data, bypass security/access controls/use limits, and overlay/modify the Services. Violations can lead to restriction, suspension, or termination. [LinkedIn User Agreement §3.4, §8.2](https://www.linkedin.com/legal/user-agreement)
- **Rate/volume limits are a ban vector.** LinkedIn reserves the right to limit how users connect and interact and to restrict/suspend accounts for breach or misuse. High-volume automated applications are exactly the pattern anti-abuse systems look for. [LinkedIn User Agreement §3.4](https://www.linkedin.com/legal/user-agreement)
- **Indeed explicitly prohibits third-party apply automation.** Indeed's Terms of Service state: "Use of any automation, scripting, or bots to automate the Indeed Apply process outside of Indeed's official vendors and tooling is prohibited." Indeed may also impose daily application limits and require email/phone verification. This is a direct contractual prohibition, not just a technical detection risk. [Indeed Terms of Service §A.3 "Limits" (last updated Sept. 29, 2026)](https://www.indeed.com/legal)

### Inferences

- **Default flow:** user clicks "Fill this form" → extension fills visible fields → user reviews a diff → user clicks the site's own Submit button. The submit event is then trusted and the user has actually reviewed the data.
- **Never solve or bypass CAPTCHAs.** Pause, explain that the site requires human verification, and hand control back to the user. Programmatic solving is likely to violate site terms and may raise legal risk; it also escalates bot scores.
- **Programmatic filling may not update framework state.** React/Vue/Angular controlled inputs often ignore a raw `.value` assignment; use the native value setter plus `input`, `change`, and `blur` events. Even then, `isTrusted=false`, and some sites will reject or flag the fill. Build per-site adapters and a fallback.
- **Provide a clipboard/manual fallback.** Copying a value for the user to paste preserves trusted input events and avoids injecting PII into the page. For sensitive fields, this may be safer than programmatic filling.
- **Do not fill hidden fields or honeypots.** Only fill fields that are visible, enabled, and confirmed by the user. Hidden-field filling is a common bot signal and can corrupt the application.
- **File uploads require a user action.** Browsers do not let scripts freely set file-input contents for security reasons; prompt the user to select/drag the resume. Do not try to spoof a file selection.
- **Human pacing.** Add per-site and per-day limits, require a deliberate action per application, and never offer "apply to 100 jobs" bulk mode. This reduces ban risk and aligns with the human-in-the-loop design.
- **Challenge detection.** Detect CAPTCHA/challenge iframes and bot-block pages, stop automation, and surface a clear "the site needs you" state. Do not retry aggressively.
- **Fingerprinting hygiene.** Avoid unnecessary `web_accessible_resources`, global content scripts, and page-visible markers. But do not attempt to spoof fingerprints or evade bot detection; that is an arms race and may violate terms.
- **Account safety.** Never store or replay job-site credentials or session cookies. Let the user log in normally in their own browser; the extension should work with the existing session. This also avoids the LinkedIn prohibition on sharing credentials/cookies.
- **Auto-submit risks:** wrong/stale resume, mis-mapped EEO answers, false attestations (work authorization, criminal history, certification), accepting arbitration/background-check terms without review, duplicate applications, and submitting before the user notices a required upload. These are product-trust and legal risks, not just accuracy bugs.

### Gaps

- No public, authoritative list of which ATS vendors block or flag extension-driven filling; behavior varies by vendor, tenant configuration, and bot-management vendor.
- Detection behavior changes frequently; empirical testing per target site is required.
- The legal status of circumventing CAPTCHA/bot measures is jurisdiction-specific and unsettled; do not rely on a technical workaround as a legal answer.
- Indeed's terms were reviewed and explicitly prohibit third-party automation of Indeed Apply; major ATS vendors' (Workday, Greenhouse, Lever, iCIMS, etc.) terms and bot-detection behavior were not reviewed and should be checked site by site before enabling them.

---

## 6. Product trust patterns

### Takeaway
Trust is the product. Default to "fill, review, user submits," show provenance and confidence for every value, require explicit confirmation for sensitive fields, provide undo and a redacted audit log, never store site credentials, and make deletion/export first-class. Local-first architecture is a trust advantage only if it is honestly disclosed and technically true.

### Cited Findings

- **Prominent, in-product disclosure and consent.** CWS requires disclosure of data types and uses before collection, with an affirmative action in the product UI; a privacy policy alone is insufficient. [User Data FAQ §10](https://developer.chrome.com/docs/webstore/program-policies/user-data-faq); [Disclosure Requirements](https://developer.chrome.com/docs/webstore/program-policies/disclosure-requirements)
- **No human reading without consent.** Limited Use prohibits humans reading user data except for specific consented support, security, law, or aggregate/anonymized internal operations. [Limited Use](https://developer.chrome.com/docs/webstore/program-policies/limited-use)
- **No surprises / no deceptive behavior.** Products may not misrepresent functionality or include non-obvious functionality; settings changes require knowledge, consent, and easy reversal. [Misleading or Unexpected Behavior](https://developer.chrome.com/docs/webstore/program-policies/unexpected-behavior)
- **Extension storage is not encrypted.** Do not persist PII in `chrome.storage`; use the companion app's encrypted store for durable data and `chrome.storage.session` only for ephemeral state. [OWASP §9](https://cheatsheetseries.owasp.org/cheatsheets/Browser_Extension_Vulnerabilities_Cheat_Sheet.html)
- **Separate extension UI protects PII.** Rendering PII into the page DOM exposes it to page scripts; use popup/options/side panel. Shadow DOM is not sufficient. [OWASP §11](https://cheatsheetseries.owasp.org/cheatsheets/Browser_Extension_Vulnerabilities_Cheat_Sheet.html)
- **Data-subject rights need product surfaces.** GDPR rights (access, rectification, erasure, portability, restriction, objection) require usable export/delete/correct flows, not just a policy. [GDPR Art. 12–22](https://gdpr-info.eu/chapter-3/)
- **Breach transparency.** GDPR requires notification to authorities and, for high risk, to data subjects; DPDP requires breach intimation under the Rules. Build a notification capability. [GDPR Art. 33–34](https://gdpr-info.eu/art-33-gdpr/); [DPDP Rules 2025, Rule 7](https://www.dpdpa.in/dpdpa_rules_2025/Rule_0.htm)

### Inferences

- **Review-before-submit is the core safety control.** Show a side-by-side or diff view: field label, value to fill, source (profile/resume/manual), confidence, and whether the field is required. Let the user edit inline before filling.
- **Field-level confirmation for sensitive fields.** SSN, passport, financial data, EEO/demographics, disability, veteran status, criminal history, work authorization, salary, and references' contact details should require an explicit per-field click, not a blanket "fill all."
- **Dry run.** Offer "Preview what will be filled" with no writes, and a "Fill without submitting" mode. Show the exact origin that will receive each value.
- **Undo.** Snapshot the form's relevant field values before filling and offer one-click revert. Test against framework-controlled inputs; a naive value reset may not restore UI state.
- **Audit log.** Local, append-only, exportable (JSON/CSV), with timestamp, site origin, field identifier, source, action (filled/edited/skipped/submitted), and a salted hash or masked value. Never log full SSN/passport/EEO answers. Let the user delete the log.
- **Never store job-site credentials.** Use the user's existing browser session; if login is required, pause and ask the user to sign in. Do not capture passwords, cookies, or tokens. This aligns with LinkedIn's credential-sharing prohibition and reduces breach impact.
- **Sensitive-field pause.** Hard-code a "stop and ask" list; do not let site-specific adapters override it. Default to "leave blank" for EEO questions and let the user choose.
- **Redaction.** Mask sensitive values in the UI until the user reveals them; auto-clear clipboard after a short timeout; avoid screenshots in support flows; scrub logs and crash reports.
- **Local vs cloud transparency.** Onboarding should state, in plain language: what is stored locally, what (if anything) goes to the cloud, who can access it, how long it is retained, and how to delete it. If cloud sync is off by default, say so prominently.
- **Per-site controls.** Allow the user to disable the extension on specific origins, and maintain a denylist for sites whose terms prohibit automation.
- **Consent receipt.** Record the version of the disclosure/consent the user accepted, with timestamp, and show it in settings. Re-consent on material changes.
- **Export and delete.** One-click export of all data (including resumes and EEO answers) and one-click delete with confirmation. Provide a deletion receipt and propagate to backups.
- **Kill switch.** A visible "pause all filling" control, plus a remote feature flag to disable a broken/dangerous site adapter (remote config only, no remote code).
- **Support access.** Require explicit, specific, time-boxed consent before support views any PII; log the access; prefer user-side redacted diagnostics.
- **No dark patterns.** Do not pre-check consent, hide the skip option, or make deletion hard to find. These are both trust and regulatory risks.
- **Publish trust artifacts.** A security page, privacy policy, sub-processor list, data-retention summary, vulnerability disclosure policy, and independent security testing summary. These help CWS review and user trust.

### Gaps

- There is no established UX standard for AI-assisted form filling; usability and trust patterns need user testing.
- Audit-log tamper-evidence (hash chain, signed logs) is a design choice; no regulatory standard mandates a specific format.
- The effectiveness of "local-only" messaging depends on verifiable architecture; marketing claims should be reviewed by counsel and security.

---

## Consolidated source list

**Chrome Web Store and extension platform**
- [Chrome Web Store Program Policies](https://developer.chrome.com/docs/webstore/program-policies)
- [Program Policies (single page)](https://developer.chrome.com/docs/webstore/program-policies/policies)
- [Quality Guidelines (single purpose)](https://developer.chrome.com/docs/webstore/program-policies/quality-guidelines)
- [Quality Guidelines FAQ](https://developer.chrome.com/docs/webstore/program-policies/quality-guidelines-faq)
- [Use of Permissions](https://developer.chrome.com/docs/webstore/program-policies/permissions)
- [Limited Use](https://developer.chrome.com/docs/webstore/program-policies/limited-use)
- [Disclosure Requirements](https://developer.chrome.com/docs/webstore/program-policies/disclosure-requirements)
- [User Data FAQ](https://developer.chrome.com/docs/webstore/program-policies/user-data-faq)
- [Additional Requirements for Manifest V3](https://developer.chrome.com/docs/webstore/program-policies/mv3-requirements)
- [Misleading or Unexpected Behavior](https://developer.chrome.com/docs/webstore/program-policies/unexpected-behavior)
- [Chrome Web Store review process](https://developer.chrome.com/docs/webstore/review-process)
- [Extension security best practices](https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure)
- [Permission warnings](https://developer.chrome.com/docs/extensions/develop/concepts/permission-warnings)
- [Manifest "key" / consistent extension ID](https://developer.chrome.com/docs/extensions/reference/manifest/key)
- [Native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- [chrome.storage API](https://developer.chrome.com/docs/extensions/reference/api/storage)
- [Content security policy (Manifest V3)](https://developer.chrome.com/docs/extensions/reference/manifest/content-security-policy)
- [activeTab permission](https://developer.chrome.com/docs/extensions/develop/concepts/activeTab)

**Security and privacy engineering**
- [OWASP Browser Extension Vulnerabilities Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Browser_Extension_Vulnerabilities_Cheat_Sheet.html)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
- [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)
- [OWASP Application Security Verification Standard (ASVS)](https://owasp.org/www-project-application-security-verification-standard/)
- [Electron safeStorage](https://www.electronjs.org/docs/latest/api/safe-storage)
- [SQLCipher](https://www.zetetic.net/sqlcipher/)

**GDPR / UK GDPR**
- [GDPR Art. 3 (territorial scope)](https://gdpr-info.eu/art-3-gdpr/)
- [GDPR Art. 4 (definitions)](https://gdpr-info.eu/art-4-gdpr/)
- [GDPR Art. 5 (principles)](https://gdpr-info.eu/art-5-gdpr/)
- [GDPR Art. 6 (lawful basis)](https://gdpr-info.eu/art-6-gdpr/)
- [GDPR Art. 7 (consent)](https://gdpr-info.eu/art-7-gdpr/)
- [GDPR Art. 9 (special categories)](https://gdpr-info.eu/art-9-gdpr/)
- [GDPR Art. 12–22 (data-subject rights)](https://gdpr-info.eu/chapter-3/)
- [GDPR Art. 17 (erasure)](https://gdpr-info.eu/art-17-gdpr/)
- [GDPR Art. 25 (data protection by design/default)](https://gdpr-info.eu/art-25-gdpr/)
- [GDPR Art. 28 (processor)](https://gdpr-info.eu/art-28-gdpr/)
- [GDPR Art. 32 (security)](https://gdpr-info.eu/art-32-gdpr/)
- [GDPR Art. 33 (breach notification)](https://gdpr-info.eu/art-33-gdpr/)
- [GDPR Art. 34 (communication to data subjects)](https://gdpr-info.eu/art-34-gdpr/)
- [GDPR Art. 35 (DPIA)](https://gdpr-info.eu/art-35-gdpr/)
- [ICO: What are the rules on special category data?](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/lawful-basis/special-category-data/what-are-the-rules-on-special-category-data/)
- [ICO: Article 9 conditions guidance tool](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/lawful-basis/guidance-tool-article-9-conditions-for-processing-special-category-data/)

**India DPDP**
- [MeitY: Digital Personal Data Protection Rules 2025](https://www.meity.gov.in/documents/act-and-policies/digital-personal-data-protection-rules-2025-gDOxUjMtQWa?hl=en-US)
- [DPDP Rules 2025 text, index, and commencement table](https://www.dpdpa.in/dpdpa_rules_2025/Rule_0.htm)

**US state privacy**
- [California OAG: CCPA](https://oag.ca.gov/privacy/ccpa)
- [California Civil Code §1798.140 (definitions, including sensitive PI)](https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=CIV&sectionNum=1798.140)
- [California Privacy Protection Agency regulations](https://cppa.ca.gov/regulations/)

**Site terms and anti-automation**
- [LinkedIn User Agreement](https://www.linkedin.com/legal/user-agreement)
- [Indeed Terms of Service](https://www.indeed.com/legal)
- [MDN: Event.isTrusted](https://developer.mozilla.org/en-US/docs/Web/API/Event/isTrusted)
- [hCaptcha Developer Guide](https://docs.hcaptcha.com/)
- [Google reCAPTCHA v3](https://developers.google.com/recaptcha/docs/v3)
- [Cloudflare Turnstile](https://developers.cloudflare.com/turnstile/)
