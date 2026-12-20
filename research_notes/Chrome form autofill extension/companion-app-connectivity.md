# Companion-App Connectivity and Authentication for a Chrome Form-Filling Extension

*Research notes current as of 21 December 2026. Scope: how a Chrome/Chromium form-filling extension should securely connect to, authenticate with, and exchange data with a local companion app, and when a cloud API is the better transport. This note covers native messaging, localhost/loopback bridges, OAuth and token handling, MV3 service-worker constraints, desktop packaging, and the security model. It does not repeat the full CWS/privacy analysis in `privacy-security-compliance.md` or the data-model design in `profile-data-model-extensibility.md`; it cross-references them where relevant.*

**Product assumption:** a Chrome/Chromium extension plus a local companion app that stores resumes, cover letters, work history, EEO/demographic answers, preferences, and other user context. The user signs in to the companion app. The extension fills third-party job-application, admission, and similar forms with a human in the loop. The app may be closed when the user starts a fill.

---

## 1. Executive summary and architecture options

### Takeaway
There are three viable transports: **native messaging**, a **loopback HTTP/WebSocket bridge**, and a **cloud API**. None is best at everything. The strongest fit for this product is a **hybrid**: native messaging as the trusted control/pairing channel, a loopback bridge for bulk and streaming data when the app is running, and a cloud API for sign-in, sync, and backup. A thin native-messaging stdio proxy that forwards to a long-lived daemon over a Unix socket or named pipe (the Bitwarden/KeePassXC pattern) is the most robust desktop topology.

The three hard constraints that drive the design are: native messaging caps host-to-Chrome messages at **1 MB**; Chrome Web Store does **not** host or install the native host, so a separate signed installer is required; and Chrome's Local Network Access (LNA) rules make loopback calls from **content scripts** risky, while extension-origin service-worker calls with host permissions are treated as loopback and are the supported path.

### Cited Findings

- **Three supported transports, different trust and lifecycle properties.** Native messaging uses a Chrome-launched host process over stdio; a loopback bridge uses an HTTP/WebSocket server bound to `127.0.0.1`; a cloud API uses HTTPS and OAuth. Chrome documents native messaging as the way to communicate with native applications, and documents cross-origin network requests from extension service workers/extension pages. [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging); [Chrome network requests](https://developer.chrome.com/docs/extensions/develop/concepts/network-requests)
- **Native messaging is not a general-purpose bulk channel.** Chrome documents a maximum message size of **1 MB from the native host to Chrome** and **64 MiB from Chrome to the host**, with JSON/UTF-8 framing. That is adequate for control messages, field lookups, and pairing, but not for shipping multiple resumes or PDFs in one message. [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- **CWS distributes only the extension.** The native host manifest/registry entry must be written by a separate installer, and the host binary is not hosted by the Chrome Web Store. CWS policy also prohibits an extension whose single purpose is installing or launching another app. [CWS policies](https://developer.chrome.com/docs/webstore/program-policies/policies); [distribution discussion](https://stackoverflow.com/questions/45568151/how-to-distribute-a-native-messaging-host-with-chrome-extension)
- **Extension origin is loopback for LNA; content-script origin is the page.** A Chrome engineer comment in the WICG LNA issue states that an extension URL is considered to be in the `loopback` address space and that a service-worker `fetch` with host permission “should just work.” Content scripts are attributed to the page origin and can trigger LNA/CORS when they call localhost. [WICG LNA issue #41](https://github.com/WICG/local-network-access/issues/41); [Chrome network requests](https://developer.chrome.com/docs/extensions/develop/concepts/network-requests); [Extensionlaunch LNA write-up](https://extensionlaunch.com/blog/chrome-local-network-access-extension-developers/)
- **OAuth in an extension is a public-client flow.** The extension cannot keep a client secret. Use authorization code + PKCE, exact redirect URIs, and short-lived access tokens; keep refresh tokens in the companion app's OS keychain rather than in extension storage. [RFC 9700](https://www.rfc-editor.org/rfc/rfc9700); [RFC 7636](https://www.rfc-editor.org/rfc/rfc7636)
- **Google blocks embedded webviews for Google OAuth.** Google's policy blocks OAuth authorization requests from embedded webviews and returns `disallowed_useragent`; `chrome.identity.launchWebAuthFlow` is a webview-style flow, so Google-account sign-in should use `chrome.identity.getAuthToken` or an external browser + backend handoff. [Google embedded-webview announcement](https://developers.googleblog.com/en/upcoming-security-changes-to-googles-oauth-20-authorization-endpoint-in-embedded-webviews/); [chrome.identity](https://developer.chrome.com/docs/extensions/reference/api/identity)
- **Sandboxed distribution channels are a first-class constraint.** 1Password documents native-messaging breakage in Flatpak/Snap browsers; MSIX/AppX packaging can expose only execution aliases; macOS App Store sandboxing prevents writing host manifests outside the container. Plan a normal signed installer, or document unsupported channels. [1Password browser-app support](https://support.1password.com/connect-1password-browser-app/)

### Inferences

- **Recommended topology:** extension (MV3) ↔ native-messaging stdio proxy ↔ long-lived daemon over a Unix domain socket or Windows named pipe ↔ encrypted local database. The daemon owns the database, keychain access, sync, and crypto. A loopback HTTP/WebSocket endpoint is optional and should be started only when needed, bound to `127.0.0.1`, and authenticated with a token obtained through native messaging or pairing.
- **Native messaging is the control plane, not the data plane.** Use it for pairing, capability negotiation, “is the app installed/running?”, opening the app, and small field-resolution requests. Use loopback HTTP for resume/PDF upload, large answer banks, streaming, and WebSocket push.
- **Cloud is the identity and sync plane, not the primary store.** The app should remain useful offline and local-first. Cloud sync should be opt-in or clearly disclosed, with sensitive classes encrypted client-side and EEO/disability/veteran data excluded from sync/embeddings by default. This aligns with the sibling data-model note's recommendation.
- **Design for app-closed.** Native messaging can cold-start a launcher host; a loopback server cannot answer if the app is not running. The extension should show an “open app” state, deep-link into the app, and fall back to cached/cloud data only if the user has enabled it.
- **Design for multiple browsers.** Native messaging manifests are per-browser and per-extension-ID; loopback is browser-agnostic. If Edge/Brave/Arc support matters, the loopback bridge plus a per-browser manifest writer is less duplicated work than three native-messaging integrations.

### Gaps

- No single authoritative document compares native messaging, loopback, and cloud for this exact product; the recommendation is an engineering inference from the platform constraints.
- The exact CWS review treatment of a `http://127.0.0.1/*` host permission and a `nativeMessaging` permission together is discretionary; confirm with CWS developer support before submission.
- LNA behavior is still rolling out; test on the minimum Chrome version you intend to support and on the current stable/beta.

---

## 2. Native messaging: mechanics, limits, installation, and distribution

### Takeaway
Native messaging is the most Chrome-integrated option and the best pairing/control channel, but it is not a transparent socket. It requires a host manifest installed outside the extension, exact extension-origin allow-listing, a stdio JSON protocol with a 1 MB host-to-Chrome limit, and a separate installer per OS/browser. It also keeps the MV3 service worker alive while a port is open, which is useful but can mask lifecycle bugs.

### Cited Findings

**Manifest and process model**
- The native messaging host manifest is a JSON file with `name`, `description`, `path`, `type: "stdio"`, and `allowed_origins`. `allowed_origins` entries must be exact origins such as `chrome-extension://<id>/`; wildcards are not allowed. [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- The host `name` must use lowercase alphanumeric characters, underscores, and dots; it cannot start or end with a dot, and cannot contain consecutive dots. [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- `path` must be absolute on Linux and macOS; on Windows it may be relative to the manifest directory. [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- Chrome launches the host as a separate process and communicates over stdin/stdout. The host must not write protocol data to stdout outside the framing; logs belong on stderr. [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- Chrome passes the calling extension's origin as the first command-line argument; on Windows it also passes `--parent-window=<handle>` (the handle is 0 when the caller is a service worker). The host should validate the origin rather than trusting the caller blindly. [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- Messages are UTF-8 JSON preceded by a 4-byte length in native byte order. The documented limits are **1 MB host → Chrome** and **64 MiB Chrome → host**. Binary data must be base64-encoded. [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- `runtime.sendNativeMessage` starts a new host process for each message; `runtime.connectNative` opens a persistent port. `connectNative` keeps the MV3 service worker alive starting in Chrome 105. Native messaging is not available from content scripts; calls must go through the service worker or an extension page. [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging); [service-worker lifecycle](https://developer.chrome.com/docs/extensions/develop/concepts/service-workers/lifecycle)

**Installation locations**
- Windows uses the registry: `HKCU\Software\Google\Chrome\NativeMessagingHosts\<name>` for a per-user install, or `HKLM\Software\Google\Chrome\NativeMessagingHosts\<name>` for a system install. Chrome queries the 32-bit registry first, then the 64-bit registry. Edge uses `HKCU\Software\Microsoft\Edge\NativeMessagingHosts\<name>` or the HKLM equivalent. [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging); [Microsoft Edge native messaging](https://learn.microsoft.com/en-us/microsoft-edge/extensions/developer-guide/native-messaging)
- macOS uses `~/Library/Application Support/Google/Chrome/NativeMessagingHosts/<name>.json` for a per-user install and `/Library/Google/Chrome/NativeMessagingHosts/<name>.json` for a system install. Chromium uses `~/Library/Application Support/Chromium/NativeMessagingHosts/<name>.json` and `/Library/Application Support/Chromium/NativeMessagingHosts/<name>.json`. [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- Linux uses `~/.config/google-chrome/NativeMessagingHosts/<name>.json` for a per-user install and `/etc/opt/chrome/native-messaging-hosts/<name>.json` for a system install. Chromium uses `~/.config/chromium/NativeMessagingHosts/` and `/etc/chromium/native-messaging-hosts/`. [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- Chrome for Testing has separate paths starting in Chrome 146: macOS `~/Library/Application Support/Google/ChromeForTesting/NativeMessagingHosts/<name>.json` and `/Library/Google/ChromeForTesting/NativeMessagingHosts/<name>.json`; Linux `~/.config/google-chrome-for-testing/NativeMessagingHosts/<name>.json` and `/etc/opt/chrome_for_testing/native-messaging-hosts/<name>.json`. Before Chrome 146 it used the same locations as Google Chrome. [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- Firefox uses `allowed_extensions` with extension UUIDs, not `allowed_origins`; a Chrome manifest is not directly reusable. Edge and other Chromium browsers use the same manifest shape but different registry/directory locations and extension IDs. [MDN native messaging](https://developer.mozilla.org/en-US/docs/Mozilla/Add-ons/WebExtensions/Native_messaging)

**Distribution and launch behavior**
- CWS does not host the native host. A separate installer must copy the binary and write the manifest/registry key; the extension can detect a missing host and prompt the user to install. [CWS policies](https://developer.chrome.com/docs/webstore/program-policies/policies); [distribution discussion](https://stackoverflow.com/questions/45568151/how-to-distribute-a-native-messaging-host-with-chrome-extension)
- CWS “Minimum Functionality” prohibits an extension whose single purpose is “installing or launching another app, theme, webpage, or extension.” The form-filling extension must be useful on its own; the companion app can be an optional supporting component. [CWS policies](https://developer.chrome.com/docs/webstore/program-policies/policies)
- The `nativeMessaging` permission displays the warning “Communicate with cooperating native applications” and is a review-sensitive permission. [Chrome permissions list](https://developer.chrome.com/docs/extensions/reference/permissions-list)
- Chrome on Windows can launch the host directly or through `cmd.exe`. The enterprise policy `NativeHostsExecutablesLaunchDirectly` (Windows, Chrome 120+) controls this: enabled launches the executable directly; disabled uses `cmd.exe` as an intermediary; unset lets Chrome decide. Direct launch avoids quoting/exit-code problems and is the safer default for signed hosts. [Chrome Enterprise policy](https://chromeenterprise.google/policies/native-hosts-executables-launch-directly/); [Eric Lawrence write-up](https://textslashplain.com/2023/03/16/improving-native-message-host-reliability-on-windows/)
- 1Password documents that Flatpak and Snap browsers can fail to launch native messaging hosts because of sandbox confinement; the host may need to be installed inside the sandbox or the browser run unsandboxed. [1Password browser-app support](https://support.1password.com/connect-1password-browser-app/)
- MSIX/AppX-packaged apps can expose only execution aliases; browsers may not be able to launch executables inside the package directly. Bitwarden's code comments document this Windows constraint. [Bitwarden native messaging code](https://github.com/bitwarden/clients/blob/master/apps/desktop/src/main/native-messaging.main.ts)
- macOS App Store sandboxing prevents an app from writing host manifests into the user's Chrome directories; a Mac App Store build is therefore a poor fit for standard native messaging. This is an inference from the sandbox model, not a documented Chrome statement. [Apple App Sandbox](https://developer.apple.com/documentation/security/app_sandbox)
- Changing a host manifest may require a browser restart before Chrome picks it up; test this on each target browser rather than assuming hot reload. [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)

**Real-world implementations**
- Bitwarden ships a lightweight native-messaging proxy inside its desktop binary, writes the host manifests when the user enables desktop integration, and uses `allowed_extensions` for development builds. [Bitwarden desktop README](https://github.com/bitwarden/desktop/); [Bitwarden native messaging code](https://github.com/bitwarden/clients/blob/master/apps/desktop/src/main/native-messaging.main.ts)
- KeePassXC's browser extension talks to a native proxy that forwards over a Unix socket or named pipe to the running KeePassXC instance; the proxy is a separate executable, and the protocol is encrypted with TweetNaCl. [KeePassXC-Browser](https://github.com/keepassxreboot/keepassxc-browser); [KeePassXC protocol](https://raw.githubusercontent.com/keepassxreboot/keepassxc-browser/develop/keepassxc-protocol.md)
- 1Password uses a native messaging host, verifies the extension ID and host file, validates code signatures, encrypts IPC, and writes user-level manifests. Its support page documents five extension IDs and the Windows direct-launch policy. [1Password browser-app support](https://support.1password.com/connect-1password-browser-app/)

### Inferences

- **Use native messaging for pairing and control, not for resumes.** A 1 MB host-to-Chrome cap means a single PDF can exceed the channel. Send a document reference and fetch the bytes over loopback HTTP, or chunk with sequence numbers and checksums if HTTP is unavailable.
- **Ship a per-user installer by default.** HKCU on Windows, `~/Library/Application Support/...` on macOS, and `~/.config/...` on Linux avoid admin rights and reduce install friction. Offer a system-wide install for managed enterprise deployments.
- **Write manifests for every supported Chromium browser.** Chrome, Edge, Brave, and Chromium use different directories/registry keys; enumerate installed browsers or let the installer choose. Firefox needs a separate manifest and extension ID scheme.
- **Keep the host binary in a protected install directory.** If the manifest points to a user-writable path, a same-user attacker can replace the binary and inherit the extension's trust. Code-sign the binary, install under Program Files/Applications/`/opt`, and verify the path at launch.
- **Pin the extension ID with the manifest `key` field.** `allowed_origins` is exact, so an unpacked development ID that changes on every reload will break native messaging. The `key` field keeps the ID stable across dev and production. [Manifest key](https://developer.chrome.com/docs/extensions/reference/manifest/key)
- **Use `connectNative` for the session, but do not rely on it for liveness.** The port keeps the service worker alive, which is convenient for a fill session, but the worker can still be terminated by Chrome or the browser can close; the host must handle stdin EOF and exit cleanly.
- **Treat the host as a security boundary.** It runs outside the browser sandbox with the user's privileges. Validate `argv[1]`, validate every JSON message against a schema, cap message sizes, avoid shell interpolation, and never expose arbitrary file or command operations.
- **Handle the “host missing” path explicitly.** Native messaging fails if the manifest is absent, the path is wrong, the binary is quarantined, or the browser is sandboxed. The extension should detect the failure and show an install/repair flow rather than a generic error.

### Gaps

- Exact manifest locations for every Chromium derivative (Brave, Arc, Vivaldi, Opera) were not individually verified; test the browsers you support.
- Whether Chrome caches host manifests until restart was not verified with a controlled test.
- macOS App Store, MSIX, and Flatpak/Snap behavior is partly inferred from platform sandboxing and vendor documentation; test the actual distribution channels.
- Chrome, Chromium, and Chrome for Testing paths are now captured from the current Chrome doc; confirm the Chrome for Testing paths match the installed version, since they changed in Chrome 146.

---

## 3. Loopback HTTP/WebSocket bridge: mechanics, discovery, and hardening

### Takeaway
A loopback bridge is the best bulk-data transport and the most browser-agnostic option, but it opens a local network port and therefore needs real authentication, Origin/Host validation, and careful discovery. The extension service worker should make the calls; content scripts should not. Bind to `127.0.0.1`, use a per-install bearer token, validate `Origin` and `Host`, reject wildcard CORS, and prefer a native-messaging handshake for port/token discovery.

### Cited Findings

**CORS and extension origins**
- Chrome extension service workers and extension pages with host permissions can make cross-origin requests that would be blocked for a normal web page; the extension origin is not subject to the same-origin policy in the same way. [Chrome network requests](https://developer.chrome.com/docs/extensions/develop/concepts/network-requests)
- Content scripts run in the page's origin for network purposes; a `fetch` from a content script to `http://127.0.0.1` is treated like a request from the page and is subject to CORS and LNA. [Chrome network requests](https://developer.chrome.com/docs/extensions/develop/concepts/network-requests); [Extensionlaunch LNA write-up](https://extensionlaunch.com/blog/chrome-local-network-access-extension-developers/)
- A loopback server should still send `Access-Control-Allow-Origin` with the exact `chrome-extension://<id>` origin, not `*`, and should handle preflight for custom headers. [MDN CORS](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS)
- WebSockets are not subject to CORS. The browser sends an `Origin` header, and the server must validate it; otherwise a malicious page can open a cross-site WebSocket to the local server (CSWSH). [RFC 6455 §10.2](https://www.rfc-editor.org/rfc/rfc6455); [OWASP WebSocket security](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html)

**Local Network Access**
- Chrome 142 introduced LNA permission checks for requests from public websites to local IPs/loopback and from local websites to loopback, motivated by CSRF against local devices and fingerprinting. [Chrome LNA blog](https://developer.chrome.com/blog/local-network-access); [ChromeStatus feature](https://chromestatus.com/api/v0/features/5152728072060928)
- Chrome 145 split the permission into `local-network` and `loopback-network`, keeping `local-network-access` as an alias. [Chrome 145 release notes](https://developer.chrome.com/release-notes/145)
- ChromeStatus rollout notes indicate WebSocket/WebTransport coverage in Chrome 147 and staged rollout steps at 145/147/152. [ChromeStatus feature](https://chromestatus.com/api/v0/features/5152728072060928)
- The WICG LNA spec defines the permission and address-space model. [WICG LNA spec](https://wicg.github.io/local-network-access/)
- On 2025-09-03, Chrome collaborator hubertchao commented on WICG issue #41: “An extension URL is considered to be in the loopback address space”; a fetch from an extension service worker “should just work (assuming the extension has host_permission to make the call)”; the comment also links Chromium issue 435246545 and says it can be tested now. The issue was closed as completed on 2025-09-12; a 2026-03-17 comment notes Firefox triggers LNA on extension pages loaded in iframes (bug 2023758). [WICG issue #41](https://github.com/WICG/local-network-access/issues/41)
- Extensionlaunch quotes Chrome's adoption guide as saying Chrome has “no plans to apply LNA restrictions to extensions” and that extensions with host permissions are allowed; the article also reports that content-script fetches triggered LNA in Chromium 153. This is secondhand and should be checked against the adoption guide before publication. [Extensionlaunch LNA write-up](https://extensionlaunch.com/blog/chrome-local-network-access-extension-developers/)
- PNA (Private Network Access) was put on hold; LNA is the replacement. [Chrome PNA on hold](https://developer.chrome.com/blog/pna-on-hold)

**Binding, ports, and secure contexts**
- `http://127.0.0.1` and `http://localhost` are potentially trustworthy secure contexts, so a loopback server does not need TLS to avoid mixed-content or insecure-origin errors. [MDN Secure Contexts](https://developer.mozilla.org/en-US/docs/Web/Security/Secure_Contexts); [W3C Secure Contexts](https://w3c.github.io/webappsec-secure-contexts/)
- RFC 8252 explicitly permits loopback HTTP redirects for native-app OAuth and treats the loopback interface as acceptable without TLS. [RFC 8252 §8.3](https://www.rfc-editor.org/rfc/rfc8252)
- Chrome blocks a list of restricted ports (`kRestrictedPorts` in `net/base/port_util.cc`), including 0 (marked “Not in Fetch Spec”), 1, 7, 9, 6000, and 6665–6669. A loopback server should avoid these. [Chromium port_util.cc](https://chromium.googlesource.com/chromium/src.git/+/refs/heads/main/net/base/port_util.cc)
- Binding to `0.0.0.0` exposes the service on every interface and can trigger firewall prompts; binding to `127.0.0.1` keeps it local. The “0.0.0.0 Day” research showed public websites could reach local services through `0.0.0.0` before browser fixes. [Oligo 0.0.0.0 Day](https://www.oligo.security/blog/0-0-0-0-day-exploiting-localhost-apis-from-the-browser)
- DNS rebinding can make a malicious domain resolve to `127.0.0.1`; the server must validate the `Host` header against `127.0.0.1:<port>`/`localhost:<port>` rather than trusting the connection alone. [OWASP DNS rebinding](https://owasp.org/www-community/attacks/DNS_Rebinding)

**Discovery and authentication patterns**
- Fixed port: simplest, but collision-prone and predictable. Port-range scanning: slow, noisy, and can look like scanning behavior. Native-messaging handshake: the extension asks the host for the current port and a token; this is the cleanest discovery mechanism if native messaging is installed. [KeePassXC protocol](https://raw.githubusercontent.com/keepassxreboot/keepassxc-browser/develop/keepassxc-protocol.md)
- A port file is not useful to an extension because extensions cannot read arbitrary filesystem paths without a native host or file-system access API.
- mDNS/Bonjour is not available to extension service workers for this purpose; do not plan on it.
- Pairing can use a one-time code displayed by the app and entered in the extension (or vice versa), exchanged for a long-lived pairing secret. The secret should be stored in the app's OS keychain; the extension should hold only a short-lived session token.
- Bearer tokens belong in the `Authorization` header, not in a URL query string, where they can leak through logs, history, and referrers. [OWASP REST security](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html)

### Inferences

- **Recommended loopback stack:** HTTP/1.1 or HTTP/2 over `127.0.0.1` with JSON; WebSocket only for push/streaming. Use `POST` for mutations, idempotency keys, request size limits, timeouts, and structured errors. Do not expose a generic file API; expose narrow operations such as “resolve field,” “get document,” and “record fill.”
- **Discovery order:** try native-messaging handshake first (port + token + protocol version); fall back to a fixed port only if native messaging is unavailable; never scan a wide port range on every page load. Cache the handshake result for the browser session.
- **Authentication order:** pairing secret → short-lived session token → per-request bearer. Bind the token to the extension ID and a device/profile identifier. Rotate on unpair and on suspicious activity. Rate-limit failed attempts and lock out after a threshold.
- **Validate both `Origin` and `Host`.** `Origin` stops browser-based cross-site requests; `Host` stops DNS rebinding. A non-browser local process can forge both, so the bearer token is the real authentication. Do not treat CORS or LNA as authentication.
- **Do not use cookies.** Cookies introduce CSRF and SameSite complexity, and an extension service worker does not need them. Use an explicit `Authorization` header and a custom request header to force preflight.
- **Keep the server off until needed.** Start the loopback listener only after the user signs in/pairs, or only for the duration of a fill. A server that is not listening cannot be probed. If the app must listen continuously, keep the attack surface minimal and log access.
- **Use TLS only if you have a concrete threat model that requires it.** Loopback traffic does not cross a network, public CAs cannot issue for `localhost`, and self-signed certificates create trust errors. If you need transport encryption inside the machine, use the daemon's Unix socket/named pipe with OS access controls instead of inventing a local PKI.
- **Treat loopback as a local IPC boundary, not a web API.** Disable directory listing, stack traces, permissive methods, and verbose version headers. Return minimal errors so a malicious page cannot fingerprint the app.
- **Plan for app-closed and port-conflict states.** If the port is taken, the app should bind another port and advertise it via native messaging; the extension should show “app not running” and offer a deep link to launch it.

### Gaps

- The exact LNA behavior for extension service-worker fetches on Chrome 145–153 should be tested on the minimum supported version; the WICG comment is strong but not a spec guarantee.
- The CWS warning text for a `http://127.0.0.1/*` host permission was not captured; verify in the Developer Dashboard before finalizing the permission narrative.
- Windows/macOS firewall prompt behavior for loopback-only listeners is inferred; test on clean machines.
- No authoritative guidance was found on the maximum safe loopback request size for extension `fetch`; choose explicit limits and test.
- The browser-restart behavior for native-messaging manifest changes and the exact Chrome-for-Testing paths remain gaps.

---

## 4. Cloud API, OAuth, and token handling

### Takeaway
A cloud API is the right place for sign-in, sync, backup, and multi-device account management, but it is the wrong place to put the primary copy of sensitive local context unless the user opts in. The extension is a public OAuth client: use authorization code + PKCE, exact redirect URIs, short-lived access tokens, and a backend-for-frontend (BFF) or token-exchange pattern so refresh tokens never live in `chrome.storage`. For Google accounts, avoid `launchWebAuthFlow`; use `getAuthToken` or an external-browser handoff.

### Cited Findings

**OAuth standards**
- RFC 8252 (OAuth 2.0 for Native Apps, BCP 212) requires external user-agents, recommends loopback redirects with `127.0.0.1` and an ephemeral port, discourages custom URI schemes, requires PKCE, and prohibits embedded user-agents. [RFC 8252](https://www.rfc-editor.org/rfc/rfc8252)
- RFC 8628 defines the device authorization grant: the app displays a `user_code` and `verification_uri`, the user approves on another device, and the app polls the token endpoint. It defines `authorization_pending`, `slow_down`, `expired_token`, and `access_denied`, and a default polling interval of 5 seconds. [RFC 8628](https://www.rfc-editor.org/rfc/rfc8628)
- RFC 7636 defines PKCE; public clients must use it. [RFC 7636](https://www.rfc-editor.org/rfc/rfc7636)
- RFC 9700 (OAuth 2.0 Security BCP, BCP 240, January 2025) requires PKCE for public clients, prohibits implicit and password grants, recommends refresh-token rotation or sender-constrained tokens, and requires exact redirect URI matching. [RFC 9700](https://www.rfc-editor.org/rfc/rfc9700)
- RFC 9449 defines DPoP, a sender-constrained token mechanism that can bind access tokens to a client key. [RFC 9449](https://www.rfc-editor.org/rfc/rfc9449)
- RFC 7009 defines token revocation. [RFC 7009](https://www.rfc-editor.org/rfc/rfc7009)
- The OAuth 2.0 for Browser-Based Apps draft recommends a backend-for-frontend for browser-based clients and discusses token storage trade-offs; its status should be checked before relying on it as normative. [OAuth browser-based apps draft](https://datatracker.ietf.org/doc/draft-ietf-oauth-browser-based-apps/)

**Chrome identity**
- `chrome.identity.getAuthToken` obtains a Google OAuth token for the signed-in Chrome profile; it is Google-specific and requires the `oauth2` manifest section. [chrome.identity](https://developer.chrome.com/docs/extensions/reference/api/identity)
- `chrome.identity.launchWebAuthFlow` opens an authorization window and redirects to `https://<extension-id>.chromiumapp.org/*`; `getRedirectURL()` returns that URL. The provider must allow the redirect URI. [chrome.identity](https://developer.chrome.com/docs/extensions/reference/api/identity)
- `launchWebAuthFlow` is a webview-style flow; Google's embedded-webview policy blocks Google OAuth in embedded webviews and returns `disallowed_useragent`. [Google embedded-webview announcement](https://developers.googleblog.com/en/upcoming-security-changes-to-googles-oauth-20-authorization-endpoint-in-embedded-webviews/)
- Google's client-side OAuth guidance now treats the implicit flow as insecure and recommends authorization code + PKCE. [Google OAuth for client-side web apps](https://developers.google.com/identity/protocols/oauth2/javascript-implicit-flow)

**Token storage**
- `chrome.storage.local` is persistent and not encrypted; `chrome.storage.session` is in-memory and cleared when the browser session ends. [chrome.storage](https://developer.chrome.com/docs/extensions/reference/api/storage)
- OWASP notes that extension storage is not a secret vault and that `storage.session` is not exposed to content scripts by default; it is suitable for ephemeral state, not durable refresh tokens. [OWASP Browser Extension Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Browser_Extension_Vulnerabilities_Cheat_Sheet.html); [chrome.storage](https://developer.chrome.com/docs/extensions/reference/api/storage)
- Electron `safeStorage` uses macOS Keychain, Windows DPAPI, or Linux KWallet/libsecret; on Linux without a secret store the `basic_text` fallback is effectively unprotected. [Electron safeStorage](https://www.electronjs.org/docs/latest/api/safe-storage)
- The sibling privacy note covers SQLCipher, keychain wrapping, and PII classification in more depth. [Privacy/security note](./privacy-security-compliance.md)

### Inferences

- **Use the companion app as the OAuth client when possible.** The app can use the system browser + loopback redirect (RFC 8252) or device flow, keep the refresh token in the OS keychain, and hand the extension a short-lived access token through native messaging or the loopback bridge. The extension never sees a refresh token.
- **If the extension must initiate OAuth, use `launchWebAuthFlow` only for non-Google providers.** For Google, use `getAuthToken` or open a normal browser tab to your backend, complete auth there, and hand a one-time code back to the extension via `chromiumapp.org` redirect or polling. Test the actual Google flow; `launchWebAuthFlow` may be classified as an embedded webview.
- **Prefer authorization code + PKCE with a BFF.** The BFF holds the provider client secret, exchanges the code, and issues a short-lived, audience-restricted token to the extension. This avoids putting provider refresh tokens in the extension and gives the backend a revocation point.
- **Use device flow as the fallback for extension-only sign-in.** It avoids redirect URI complexity and works when the user's browser profile is not signed in to Google. The UX cost is a code entry step; show the verification domain clearly to reduce phishing risk.
- **Token lifetimes:** access token 5–15 minutes; refresh token long-lived but rotated; pairing/session token scoped to the extension and device; revoke on unpair, sign-out, and suspicious activity. Use DPoP or mTLS only if the threat model justifies the complexity.
- **Never put tokens in URLs.** Use the `Authorization` header or the first WebSocket message. Redact tokens from logs, crash reports, and analytics. Do not store tokens in `chrome.storage.local` or sync them across devices.
- **Cloud sync must be opt-in and class-aware.** EEO/disability/veteran data, government IDs, and free-text resumes should not be uploaded by default. If sync is offered, encrypt sensitive classes client-side and exclude them from embeddings and default LLM prompts, consistent with the sibling data-model note.
- **Design for offline and conflict.** The extension/app should queue writes, retry with idempotency keys, and resolve conflicts per field. Do not let a cloud outage block a local fill.

### Gaps

- Whether `launchWebAuthFlow` is always classified as an embedded webview by Google was not confirmed with a live test; the policy and the flow type make it a strong risk, but test before shipping.
- The exact CWS review treatment of `chromiumapp.org` redirects and OAuth client IDs is not documented in one place; confirm with CWS support.
- The browser-based apps draft's current status and normative recommendations should be re-checked before citing it as a standard.
- Backend sync-engine choice (PowerSync, Electric, CRDT, custom) is covered in the sibling data-model note; this note does not benchmark them.

---

## 5. MV3 service-worker lifecycle, sync, and transport behavior

### Takeaway
MV3 service workers are event-driven and short-lived. Native-messaging ports and WebSocket activity can keep them alive, but that is a side effect, not a design. Model the extension as a stateless client: persist only ephemeral state in `storage.session`, durable state in the app, reconnect on wake, and use alarms for periodic work. Bulk data should go over HTTP, not extension messaging or native messaging.

### Cited Findings

- The MV3 service worker terminates after 30 seconds of inactivity; events and extension API calls reset the timer; a single request can run for up to 5 minutes. [Service-worker lifecycle](https://developer.chrome.com/docs/extensions/develop/concepts/service-workers/lifecycle)
- WebSocket messages reset the service-worker idle timer starting in Chrome 116. [Service-worker lifecycle](https://developer.chrome.com/docs/extensions/develop/concepts/service-workers/lifecycle)
- `runtime.connectNative` keeps the service worker alive starting in Chrome 105. [Service-worker lifecycle](https://developer.chrome.com/docs/extensions/develop/concepts/service-workers/lifecycle)
- `chrome.alarms` has a minimum interval of 30 seconds starting in Chrome 120. [chrome.alarms](https://developer.chrome.com/docs/extensions/reference/api/alarms)
- When the service worker terminates, open ports and WebSockets close; the native host sees stdin close and should exit. [Service-worker lifecycle](https://developer.chrome.com/docs/extensions/develop/concepts/service-workers/lifecycle); [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- `chrome.storage.session` is in-memory, cleared at browser-session end, and not exposed to content scripts by default; `chrome.storage.local` is persistent and unencrypted. [chrome.storage](https://developer.chrome.com/docs/extensions/reference/api/storage)
- Extension messaging uses JSON serialization; large payloads should be avoided. The documented native-messaging limits are 1 MB host → Chrome and 64 MiB Chrome → host. [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)

### Inferences

- **State model:** the extension holds a short-lived session token, the current fill session ID, and a small cache of field descriptors. The app holds the canonical profile, documents, and durable tokens. Do not put PII or refresh tokens in extension storage.
- **Connection model:** open the native-messaging port or loopback connection on demand, not at browser startup. Reconnect with exponential backoff after service-worker wake. Treat disconnect as normal.
- **Keepalive trade-off:** a native-messaging port or a WebSocket with heartbeats can keep the worker alive, but this increases battery/CPU use and hides lifecycle bugs. Use it only during an active fill; otherwise let the worker sleep and rely on events/alarms.
- **Bulk transfer:** use loopback HTTP with streaming or multipart upload for resumes/PDFs. If native messaging is the only channel, chunk at well under 1 MB, include a transfer ID, sequence number, total size, and checksum, and reassemble in the app. Prefer HTTP.
- **Push vs pull:** for cloud updates, use a WebSocket while the UI is open; otherwise use `chrome.alarms` to poll at a low frequency. SSE/EventSource support in MV3 service workers is uncertain; test before depending on it.
- **Conflict handling:** per-field last-write-wins is simple but can lose data; version vectors or append-only assertions with user resolution are safer for high-trust fields. The sibling data-model note recommends append-only assertions with provenance and explicit resolution.
- **Idempotency:** every write over loopback/cloud should carry an idempotency key so retries after a service-worker restart do not duplicate fills or documents.
- **Timeouts:** set explicit request timeouts and abort long fetches; a service worker can be killed while a request is in flight. Persist enough state to resume or fail cleanly.

### Gaps

- SSE/EventSource behavior in MV3 service workers was not verified; WebSocket is the safer documented push channel.
- Exact `chrome.storage` quotas were not captured in this note; the sibling data-model note discusses storage design, and Chrome docs should be checked before sizing caches.
- Offscreen documents may be usable for some long-running work, but their allowed reasons and lifetime were not verified; do not assume they are a general background runtime.
- The 5-minute request limit and 30-second idle timeout are documented, but real-world termination can be more aggressive under memory pressure; test on low-memory machines.

---

## 6. Desktop companion stack: Electron, Tauri, or daemon

### Takeaway
The transport choice is independent of the UI framework, but the desktop stack determines packaging, keychain access, autostart, single-instance behavior, and update security. A thin native-messaging proxy plus a long-lived daemon is the most robust architecture; Electron or Tauri can provide the UI. Whichever stack is chosen, code-sign/notarize builds, store secrets in the OS keychain, enforce a single instance, and sign updates.

### Cited Findings

**Electron**
- Electron's security checklist recommends context isolation, sandboxing, disabling Node integration in renderers, a strict CSP, validating IPC senders, limiting navigation, and disabling or limiting the remote module. [Electron security](https://www.electronjs.org/docs/latest/tutorial/security)
- `safeStorage` uses the OS keychain/DPAPI/libsecret; the Linux `basic_text` fallback is not real encryption. [Electron safeStorage](https://www.electronjs.org/docs/latest/api/safe-storage)
- `app.setLoginItemSettings`, `app.requestSingleInstanceLock`, and `app.setAsDefaultProtocolClient` cover autostart, single-instance, and deep-link registration. [Electron app API](https://www.electronjs.org/docs/latest/api/app)
- Electron's auto-updater supports signed updates; macOS requires code signing/notarization for a smooth update and keychain experience. [Electron autoUpdater](https://www.electronjs.org/docs/latest/api/auto-updater)

**Tauri**
- Tauri v2 uses capabilities and permissions to restrict what the webview can call; the isolation pattern can further separate trusted and untrusted code. [Tauri security](https://v2.tauri.app/security/)
- Official plugins cover autostart, single-instance, deep linking, updater, stronghold, and keyring. [Tauri autostart](https://v2.tauri.app/plugin/autostart/); [Tauri single-instance](https://v2.tauri.app/plugin/single-instance/); [Tauri deep linking](https://v2.tauri.app/plugin/deep-linking/); [Tauri updater](https://v2.tauri.app/plugin/updater/); [Tauri stronghold](https://v2.tauri.app/plugin/stronghold/)
- Tauri's updater verifies signatures; the public key is configured in the app, and updates should be served over HTTPS. [Tauri updater](https://v2.tauri.app/plugin/updater/)
- Tauri uses the system WebView (WebView2 on Windows, WKWebView on macOS, WebKitGTK on Linux), so behavior and rendering vary by OS. [Tauri architecture](https://v2.tauri.app/concept/architecture/)

**Daemon pattern**
- KeePassXC's browser integration uses a native proxy that forwards to the running KeePassXC instance over a Unix socket or named pipe; the proxy is intentionally thin. [KeePassXC-Browser](https://github.com/keepassxreboot/keepassxc-browser); [KeePassXC protocol](https://raw.githubusercontent.com/keepassxreboot/keepassxc-browser/develop/keepassxc-protocol.md)
- Bitwarden's desktop app embeds a native-messaging proxy and an IPC server; the browser talks to the proxy, and the proxy talks to the desktop app. [Bitwarden native messaging code](https://github.com/bitwarden/clients/blob/master/apps/desktop/src/main/native-messaging.main.ts)
- 1Password's native host validates the extension ID, host file, and code signature, and encrypts IPC; its support page documents sandboxed-browser problems. [1Password browser-app support](https://support.1password.com/connect-1password-browser-app/)

### Inferences

- **Best fit for this product:** a small native-messaging stdio proxy plus a daemon. The daemon owns the SQLCipher database, keychain access, sync, and document storage; it exposes a narrow local RPC over a Unix socket (macOS/Linux) or named pipe (Windows). The UI can be Electron/Tauri or a local web UI.
- **Electron vs Tauri:** Electron is faster to build and has a mature ecosystem, but it is large and needs careful hardening. Tauri is smaller and has a strong capability model, but system-WebView differences and Rust/plugin maturity add risk. Choose based on team skills and UI complexity, not transport.
- **Native messaging proxy responsibilities:** validate `argv[1]`, frame messages, enforce size limits, forward to the daemon, handle daemon-not-running, and exit on stdin EOF. Keep it small enough to audit.
- **Daemon IPC hardening:** Unix socket mode `0600`; `SO_PEERCRED` on Linux / `getpeereid` on macOS to check the peer UID; Windows named-pipe ACL restricted to the current user; JSON schema validation; message size limits; timeouts; no shell interpolation; version negotiation.
- **Executable verification:** verify the native host/proxy binary path and signature/hash before trusting it, especially on Windows where the manifest can point to a user-writable path. Bitwarden's native-messaging code is a useful reference for IPC hardening; the exact 2026 hardening commit was not captured, so verify its executable hash and peer credential checks from source history.
- **Single instance:** the daemon should bind a lock file/socket or use an OS mutex; the UI should focus the existing window. Two daemons competing for the same database/port cause data corruption and confusing “app not running” states.
- **Autostart:** optional and user-controlled. The app should work when launched manually; autostart is for convenience, not a requirement. On macOS use a LaunchAgent; on Linux a systemd user unit; on Windows a scheduled task or startup entry.
- **Updates:** sign the updater metadata and verify signatures before applying. Native host binaries are especially sensitive because Chrome will launch whatever path the manifest names; an unsigned updater is a code-execution path. Use staged rollouts and keep a rollback path.
- **Packaging:** ship a normal signed installer (MSI/EXE, PKG/DMG, DEB/RPM/AppImage). Document that Mac App Store, Flatpak, Snap, and MSIX builds may not support native messaging; offer a supported download instead of silently failing.

### Gaps

- Tauri stronghold/keyring/updater details were not fetched in depth; verify the current plugin APIs and platform support before committing.
- Electron `safeStorage` behavior on headless Linux and across desktop environments was not tested; the `basic_text` fallback is a known risk.
- macOS notarization, Windows Authenticode, and Linux package signing requirements vary by distribution; confirm before release.
- The exact Bitwarden 2026 IPC hardening commit was not captured; verify executable hash and peer credential details from the repository history.
- The best daemon IPC framing (length-prefixed JSON, protobuf, etc.) is an implementation choice; this note only requires explicit size limits and versioning.

---

## 7. Security model and threat analysis

### Takeaway
The trust boundary is the OS user, not the browser tab. A malicious website can probe loopback, forge `Origin` only if it is not a browser, and try DNS rebinding; a malicious local process can do much more. Native messaging reduces the network surface but adds a privileged host process and manifest/binary integrity risk. Loopback adds a port and token-management risk. Neither is secure without pairing, least privilege, code signing, and a clear “same-user malware is out of scope” statement.

### Cited Findings

- **Loopback is reachable by any local process.** A loopback server must authenticate every request; “it is localhost” is not authentication. [OWASP REST security](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html)
- **DNS rebinding** can bypass naive origin checks by making an attacker domain resolve to `127.0.0.1`; validate `Host` and use a token. [OWASP DNS rebinding](https://owasp.org/www-community/attacks/DNS_Rebinding)
- **Cross-site WebSocket hijacking** is possible because WebSockets are not covered by CORS; validate `Origin` and require a token. [RFC 6455 §10.2](https://www.rfc-editor.org/rfc/rfc6455); [OWASP WebSocket security](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html)
- **0.0.0.0 Day** showed public websites reaching local services through `0.0.0.0`; browsers have since blocked or gated this, but binding to `127.0.0.1` remains the correct default. [Oligo 0.0.0.0 Day](https://www.oligo.security/blog/0-0-0-0-day-exploiting-localhost-apis-from-the-browser)
- **Content scripts are not trusted.** They share a renderer with the page and can be manipulated by a hostile page; do not send secrets or full profiles to them. [Chrome security best practices](https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure); [Privacy/security note](./privacy-security-compliance.md)
- **Native messaging hosts run outside the browser sandbox** with the user's privileges; validate the caller origin, messages, and paths. [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- **Extension storage is not encrypted.** Do not persist refresh tokens or durable PII in `chrome.storage.local`. [OWASP Browser Extension Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Browser_Extension_Vulnerabilities_Cheat_Sheet.html); [chrome.storage](https://developer.chrome.com/docs/extensions/reference/api/storage)
- **Same-user malware can control the browser.** 1Password's support documentation acknowledges that malware running as the user can control the browser; vendor hardening raises the bar but does not eliminate the risk. [1Password browser-app support](https://support.1password.com/connect-1password-browser-app/)
- **Stable extension IDs matter.** `allowed_origins`, CORS allow-lists, and `web_accessible_resources` consumers depend on the extension ID; use the manifest `key` field to pin it. [Manifest key](https://developer.chrome.com/docs/extensions/reference/manifest/key)
- **CWS privacy rules still apply.** Native messaging to a local program is disclosed as a data flow even though CWS does not require encryption for same-computer native messaging. [CWS User Data FAQ](https://developer.chrome.com/docs/webstore/program-policies/user-data-faq); [Privacy/security note](./privacy-security-compliance.md)

### Inferences

**Threat model (minimum):**

| Threat | Vector | Primary mitigations |
|---|---|---|
| Malicious website probes localhost | `fetch`/WebSocket/`<img>` to `127.0.0.1` | LNA (browser gate), loopback bind, `Origin`/`Host` validation, bearer token, rate limit, minimal error detail |
| DNS rebinding | Attacker domain resolves to `127.0.0.1` | Validate `Host` against loopback names, token, reject unknown Host |
| CSWSH | Page opens WebSocket to local server | Validate `Origin`, require token in first message, reject null/unknown origins |
| Content-script leakage | Page reads filled values/DOM | Fill via extension-controlled flow, minimize data sent to content script, do not render PII in page DOM |
| Malicious extension impersonation | Forged `Origin` from non-browser client | Token is the real auth; bind token to extension ID/device; rotate on unpair |
| Local malware reads token/DB | Same-user process | OS keychain, SQLCipher, short-lived tokens, peer credentials, executable hash checks; acknowledge residual risk |
| Native host binary replacement | Manifest points to writable path | Protected install dir, code signing, path/hash verification, least-privilege install |
| Update compromise | Unsigned/fake update | Signed updates, signature verification, staged rollout, rollback |
| Pairing-code phishing | Attacker convinces user to enter code | Short expiry, one-time use, show app/domain fingerprint, rate limit, confirm on both sides |
| Token replay | Stolen bearer token | Short lifetime, rotation, DPoP/sender-constrained tokens if justified, revoke on unpair |
| PII in logs/crashes | Debug logging, analytics | Redaction, no values in logs, opt-in telemetry, audit event types only |
| Cloud sync leak | Over-broad sync, weak access control | Opt-in sync, client-side encryption for sensitive classes, per-field access control, retention limits |

**Design rules:**
- Authenticate every loopback request; authorize per operation, not just per connection.
- Keep the pairing secret in the app keychain; keep only a short-lived session token in the extension.
- Bind loopback only; never `0.0.0.0`; validate `Host`; reject unknown `Origin`.
- Use exact `allowed_origins`; pin the extension ID; keep the list minimal.
- Code-sign/notarize the host and app; verify signatures before update; protect the install directory.
- Use SQLCipher for durable PII and envelope encryption with a keychain-held key; do not store the key beside the database.
- Minimize data sent to content scripts; never send the full profile; clear values after fill.
- Log event types and field IDs, not values; redact tokens/PII; make telemetry opt-in.
- Treat same-user malware as a residual risk; do not claim “malware-proof.”

### Gaps

- No authoritative Chrome guidance defines the exact local-IPC authentication scheme; the rules above are security inference.
- Peer-credential checks identify the user, not the extension; a malicious same-user process can still connect. Token binding and executable verification raise the bar but do not eliminate the risk.
- The effectiveness of LNA against a determined local attacker is limited; LNA gates browser requests, not native processes.
- The threat model for a compromised browser/extension is not fully mitigable from the app side; document it.

---

## 8. Architecture comparison matrix

### Takeaway
Native messaging wins on trust integration and app launch; loopback wins on bulk data and browser breadth; cloud wins on multi-device and zero-install auth. The hybrid combines their strengths but has the largest operational surface, so it needs clear ownership of each channel.

| Dimension | Native messaging | Loopback HTTP/WebSocket | Cloud API | Hybrid |
|---|---|---|---|---|
| Latency | Very low (local stdio) | Very low (local HTTP) | Network RTT | Low local; network for sync |
| Setup friction | High: installer + manifest per browser | Medium: app running + pairing | Low: sign-in | High: installer + pairing + sign-in |
| Works when app is closed | Yes, if a launcher host cold-starts the app | No, unless a helper/autostart is running | Yes, with cached/cloud data | Partial |
| Offline | Yes | Yes | No/poor | Yes for local operations |
| Bulk data (resumes/PDFs) | Poor: 1 MB host→Chrome | Good: HTTP streaming/multipart | Good | Good via loopback |
| Platforms | Chrome/Chromium/Edge; Firefox needs a different manifest | Any browser that can fetch loopback | Any | Chromium-first |
| CWS review | `nativeMessaging` warning; host is separate | `http://127.0.0.1/*` host permission; review-sensitive | Easiest; no local permission | Combined review surface |
| Distribution | Separate signed installer per OS/browser | App installer | None | Both |
| Security surface | Host process, manifest/binary integrity, stdio parsing | Local port, token, CORS/LNA, DNS rebinding | OAuth/token, backend, network | Largest, but can be segmented |
| Multi-browser | Per-browser manifests/IDs | Yes | Yes | Yes |
| Multi-device | No (local only) | No (local only) | Yes | Yes via cloud |
| App integration depth | Deep | Deep | Shallow | Deep |
| Failure modes | Host missing/crashed, manifest missing, sandbox blocks launch | App closed, port conflict, LNA prompt, token lost | Network/auth/outage | More moving parts |
| Best use | Pairing, control, small messages, app launch | Bulk data, streaming, WebSocket push | Auth, sync, backup, multi-device | Recommended overall |

### Inferences

- **Do not choose one transport for everything.** Use native messaging for the trusted handshake and control, loopback for bytes, cloud for identity/sync.
- **If you must ship one transport first:** native messaging is the smallest attack surface and the best pairing channel, but it cannot carry resumes. Pair it with loopback early if document upload is core.
- **If browser breadth is the priority:** loopback + a per-browser extension build may be simpler than maintaining native-messaging manifests for every Chromium derivative.
- **If zero-install is the priority:** cloud-only is the only option, but it conflicts with the local-first/privacy-first product assumption and app-closed local context.

### Gaps

- The matrix is qualitative; no latency/throughput benchmarks were run.
- CWS review outcomes and permission warnings are discretionary and may differ by reviewer/account history.
- Multi-device sync quality depends on the backend design covered in the sibling data-model note.

---

## 9. Recommendation

### Takeaway
Build a **Chromium-first hybrid** with a thin native-messaging proxy and a long-lived daemon. Native messaging handles pairing, control, app launch, and small lookups. A loopback HTTP/WebSocket endpoint handles bulk documents and streaming when the app is running. A cloud API handles sign-in, optional sync, and backup. Keep refresh tokens in the app keychain, use short-lived extension tokens, and never put the full profile in a content script.

### Recommended design

1. **Topology**
   - Extension (MV3) ↔ native-messaging stdio proxy ↔ daemon over Unix socket/named pipe.
   - Daemon owns SQLCipher database, OS keychain, document store, sync, and crypto.
   - Optional loopback HTTP/WebSocket listener in the daemon, bound to `127.0.0.1`, started only when needed.
   - Electron or Tauri UI shell, or a local web UI served by the daemon.

2. **Pairing and auth**
   - App displays a one-time code and fingerprint; extension enters the code (or scans a QR from the app).
   - Native-messaging handshake exchanges protocol version, loopback port, and a session token.
   - Store the long-lived pairing secret in the app keychain; store only the short-lived session token in `chrome.storage.session`.
   - Bind the token to the extension ID and device; rotate on unpair; rate-limit failures.

3. **Data flow**
   - Content script extracts field descriptors and sends them to the service worker.
   - Service worker asks the daemon via native messaging (small lookups) or loopback (bulk) for ranked candidates.
   - Return only the values needed for the current field; fill; user reviews; user submits.
   - Upload resumes/PDFs over loopback HTTP, not native messaging.

4. **Cloud**
   - App signs in via system browser + loopback redirect or device flow; refresh token stays in the app keychain.
   - Extension gets a short-lived access token via native messaging/loopback; cloud calls use `Authorization: Bearer`.
   - Sync is opt-in, class-aware, and client-side encrypted for sensitive data; EEO/disability/veteran data excluded by default.
   - For Google, use `getAuthToken` or an external-browser handoff; avoid `launchWebAuthFlow` for Google accounts.

5. **Security**
   - Native messaging: exact `allowed_origins`, stable `key`, protected install dir, code signing, message schema/size limits.
   - Loopback: `127.0.0.1` only, exact `Origin`/`Host` allow-lists, bearer token, no cookies, rate limit, no content-script calls.
   - Daemon IPC: `0600` Unix socket / user-scoped named pipe, peer credential checks, executable hash verification, version negotiation.
   - Storage: SQLCipher + keychain-wrapped key; no refresh tokens/PII in `chrome.storage.local`.
   - Updates: signed updater metadata, signature verification, staged rollout, rollback.

6. **Distribution**
   - CWS extension + signed installer (MSI/EXE, PKG/DMG, DEB/RPM/AppImage).
   - Write manifests for Chrome, Edge, Brave, and Chromium; separate Firefox manifest if needed.
   - Handle Flatpak/Snap/MSIX/macOS App Store as documented-unsupported or provide a supported build.
   - Windows: recommend `NativeHostsExecutablesLaunchDirectly=1` for reliability.

### MVP sequencing

- **Phase 1 (local-only):** native-messaging pairing/control + loopback document upload + SQLCipher store. No cloud account required. This proves the core fill loop and the security boundary.
- **Phase 2 (account/sync):** cloud sign-in, optional sync/backup, multi-device, revocation, and audit. Keep local-first behavior.
- **Phase 3 (breadth):** admissions/other domains, additional browsers, protocol versioning, and enterprise deployment.

### Avoid

- A launcher-only extension that exists solely to install/open the app.
- `0.0.0.0` binding, wildcard CORS, or cookies for local auth.
- Refresh tokens or durable PII in `chrome.storage.local`.
- Localhost calls from content scripts.
- Tokens in URLs, logs, or crash reports.
- Self-signed TLS on loopback without a concrete need.
- Assuming Mac App Store/Flatpak/Snap/MSIX native messaging works.
- Sending full resumes/profiles through native messaging’s 1 MB host-to-Chrome channel.

### Gaps

- The recommendation is an engineering judgment; validate it with a spike that measures pairing UX, app-closed behavior, document upload, and CWS review feedback.
- The daemon/UI split adds packaging and update complexity; confirm the team can support three OSes before committing.
- Cloud sync is optional in this design; if the product requires multi-device from day one, move Phase 2 earlier and validate the sync engine in the sibling data-model note.

---

## 10. Pitfalls checklist

### Native messaging
- [ ] `allowed_origins` uses exact `chrome-extension://<id>/`; no wildcards.
- [ ] Extension ID is pinned with `key`; dev and production IDs are documented.
- [ ] Host manifest path is absolute on macOS/Linux; Windows relative path is intentional.
- [ ] Host writes only framed JSON to stdout; logs go to stderr.
- [ ] Host handles stdin EOF and exits; no orphan processes.
- [ ] Host validates `argv[1]` and every message; caps message sizes.
- [ ] Host binary is in a protected directory and code-signed.
- [ ] Installer writes manifests for every supported browser; uninstall removes them.
- [ ] App-closed path cold-starts or shows a clear “install/open app” flow.
- [ ] 1 MB host→Chrome limit is respected; documents go over HTTP.
- [ ] Windows direct-launch policy and `cmd.exe` fallback are tested.
- [ ] Flatpak/Snap/MSIX/macOS App Store behavior is tested or documented as unsupported.

### Loopback
- [ ] Server binds `127.0.0.1`, not `0.0.0.0`.
- [ ] `Host` is validated against loopback names; DNS rebinding is blocked.
- [ ] `Origin` is validated against the exact extension origin; null/unknown rejected.
- [ ] Bearer token is required on every request; no cookies.
- [ ] Token is not in URLs; logs redact it.
- [ ] CORS allows only the exact extension origin; no wildcard with credentials.
- [ ] WebSocket validates `Origin` and requires a token in the first message.
- [ ] Discovery uses native messaging or pairing, not wide port scans.
- [ ] Restricted ports are avoided; port conflicts are handled.
- [ ] App-closed and port-conflict states show actionable UI.
- [ ] Rate limiting and lockout are implemented.
- [ ] No directory listing, stack traces, or verbose version headers.

### OAuth/cloud
- [ ] Authorization code + PKCE; no implicit/password grant.
- [ ] Exact redirect URI; `state` validated.
- [ ] Refresh token in app keychain; extension holds short-lived access token only.
- [ ] Google flow tested; `launchWebAuthFlow` not used for Google accounts.
- [ ] Device-flow code shows the verification domain; expiry/rate limit enforced.
- [ ] Token revocation on sign-out/unpair; rotation supported.
- [ ] Sync is opt-in and class-aware; sensitive data excluded by default.
- [ ] Offline queue/idempotency/conflict handling are designed.

### MV3
- [ ] No durable state in service-worker globals.
- [ ] `storage.session` for ephemeral state; `storage.local` not used for secrets/PII.
- [ ] Reconnect/backoff after service-worker wake.
- [ ] No indefinite keepalive; native-messaging/WebSocket keepalive only during active fill.
- [ ] Alarms respect the 30-second minimum.
- [ ] Long requests have timeouts and resumable state.
- [ ] Bulk data goes over HTTP, not extension/native messaging.

### Desktop/security
- [ ] Electron/Tauri hardening: context isolation, sandbox, CSP, IPC validation.
- [ ] OS keychain used; Linux `basic_text` fallback detected and warned.
- [ ] SQLCipher/envelope encryption for durable PII; key not beside data.
- [ ] Single-instance lock; autostart optional and user-controlled.
- [ ] Code signing/notarization; signed updates; rollback path.
- [ ] Daemon IPC peer credentials/ACL; executable hash verification.
- [ ] No PII in page DOM/content scripts; extension UI for review.
- [ ] Logs/crash reports redacted; telemetry opt-in.
- [ ] Same-user malware risk documented; no “malware-proof” claims.

---

## 11. Open questions and verification gaps

- **Native messaging manifest paths:** Chrome, Chromium, and Chrome for Testing paths were verified against the current Chrome doc; verify Edge, Brave, Arc, Vivaldi, and Opera paths separately.
- **Native messaging size limits:** the Chrome doc states a 1 MB maximum for a message from the host and a 64 MiB maximum for a message to the host; check whether Edge/Chromium variants enforce the same limits.
- **Native messaging manifest caching:** determine whether Chrome requires a restart after a manifest change, and whether an extension update can trigger a re-read.
- **LNA extension exemption:** obtain Chrome's adoption guide directly and confirm the “no plans to apply LNA to extensions” quote; test service-worker and content-script fetches on Chrome 145–153.
- **LNA rollout status:** ChromeStatus shows staged rollout steps 145/147/152; confirm the current stable behavior in December 2026.
- **CWS permission warnings:** capture the exact warning text for `nativeMessaging` and `http://127.0.0.1/*` in the Developer Dashboard.
- **CWS review treatment:** ask developer support how a native-app dependency plus localhost host permission is reviewed under single-purpose/MV3 rules.
- **`launchWebAuthFlow` + Google:** run a live test with a Google OAuth client; confirm whether it returns `disallowed_useragent` and which fallback works best.
- **Chrome storage quotas:** verify `storage.local`, `storage.session`, and `storage.sync` quotas before sizing caches.
- **SSE/EventSource in MV3:** test whether streaming/SSE works reliably in a service worker; otherwise use WebSocket or alarms.
- **Offscreen documents:** verify allowed reasons/lifetime before using them for long-running work.
- **Sandboxed distribution:** test native messaging in Flatpak, Snap, MSIX, and Mac App Store builds; document supported/unsupported channels.
- **Windows firewall behavior:** test loopback-only and `0.0.0.0` listeners on clean Windows machines.
- **1Password/KeePassXC/Bitwarden details:** fetch the exact manifest contents, IPC authentication, and pairing flows from their source/docs if the report needs implementation-level precedent.
- **OAuth browser-based apps draft:** check its current status and normative recommendations.
- **Sync engine:** the sibling data-model note covers PowerSync/Electric/CRDT choices; benchmark before committing.

---

## 12. Sources

### Chrome extension platform
- [Native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- [chrome.identity](https://developer.chrome.com/docs/extensions/reference/api/identity)
- [chrome.storage](https://developer.chrome.com/docs/extensions/reference/api/storage)
- [Service-worker lifecycle](https://developer.chrome.com/docs/extensions/develop/concepts/service-workers/lifecycle)
- [Network requests](https://developer.chrome.com/docs/extensions/develop/concepts/network-requests)
- [Permissions list](https://developer.chrome.com/docs/extensions/reference/permissions-list)
- [Manifest key](https://developer.chrome.com/docs/extensions/reference/manifest/key)
- [Extension security best practices](https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure)
- [chrome.alarms](https://developer.chrome.com/docs/extensions/reference/api/alarms)

### Chrome Web Store
- [Program policies](https://developer.chrome.com/docs/webstore/program-policies/policies)
- [Review process](https://developer.chrome.com/docs/webstore/review-process)
- [User Data FAQ](https://developer.chrome.com/docs/webstore/program-policies/user-data-faq)
- [Limited Use](https://developer.chrome.com/docs/webstore/program-policies/limited-use)

### Local Network Access
- [Chrome LNA blog](https://developer.chrome.com/blog/local-network-access)
- [Chrome 145 release notes](https://developer.chrome.com/release-notes/145)
- [ChromeStatus feature](https://chromestatus.com/api/v0/features/5152728072060928)
- [WICG LNA spec](https://wicg.github.io/local-network-access/)
- [WICG issue #41](https://github.com/WICG/local-network-access/issues/41)
- [Extensionlaunch LNA write-up](https://extensionlaunch.com/blog/chrome-local-network-access-extension-developers/)
- [PNA on hold](https://developer.chrome.com/blog/pna-on-hold)

### OAuth and identity
- [RFC 8252](https://www.rfc-editor.org/rfc/rfc8252)
- [RFC 8628](https://www.rfc-editor.org/rfc/rfc8628)
- [RFC 7636](https://www.rfc-editor.org/rfc/rfc7636)
- [RFC 9700](https://www.rfc-editor.org/rfc/rfc9700)
- [RFC 9449](https://www.rfc-editor.org/rfc/rfc9449)
- [RFC 7009](https://www.rfc-editor.org/rfc/rfc7009)
- [OAuth browser-based apps draft](https://datatracker.ietf.org/doc/draft-ietf-oauth-browser-based-apps/)
- [Google embedded-webview announcement](https://developers.googleblog.com/en/upcoming-security-changes-to-googles-oauth-20-authorization-endpoint-in-embedded-webviews/)
- [Google client-side OAuth guidance](https://developers.google.com/identity/protocols/oauth2/javascript-implicit-flow)

### Desktop stack
- [Electron security](https://www.electronjs.org/docs/latest/tutorial/security)
- [Electron safeStorage](https://www.electronjs.org/docs/latest/api/safe-storage)
- [Electron app API](https://www.electronjs.org/docs/latest/api/app)
- [Electron autoUpdater](https://www.electronjs.org/docs/latest/api/auto-updater)
- [Tauri security](https://v2.tauri.app/security/)
- [Tauri autostart](https://v2.tauri.app/plugin/autostart/)
- [Tauri single-instance](https://v2.tauri.app/plugin/single-instance/)
- [Tauri deep linking](https://v2.tauri.app/plugin/deep-linking/)
- [Tauri updater](https://v2.tauri.app/plugin/updater/)
- [Tauri stronghold](https://v2.tauri.app/plugin/stronghold/)
- [Tauri architecture](https://v2.tauri.app/concept/architecture/)

### Security references
- [Oligo 0.0.0.0 Day](https://www.oligo.security/blog/0-0-0-0-day-exploiting-localhost-apis-from-the-browser)
- [MDN Secure Contexts](https://developer.mozilla.org/en-US/docs/Web/Security/Secure_Contexts)
- [W3C Secure Contexts](https://w3c.github.io/webappsec-secure-contexts/)
- [Chromium restricted ports](https://chromium.googlesource.com/chromium/src.git/+/refs/heads/main/net/base/port_util.cc)
- [RFC 6455](https://www.rfc-editor.org/rfc/rfc6455)
- [OWASP WebSocket security](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html)
- [OWASP DNS rebinding](https://owasp.org/www-community/attacks/DNS_Rebinding)
- [OWASP REST security](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html)
- [OWASP Browser Extension Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Browser_Extension_Vulnerabilities_Cheat_Sheet.html)

### Real-world implementations and distribution
- [Bitwarden desktop](https://github.com/bitwarden/desktop/)
- [Bitwarden native messaging code](https://github.com/bitwarden/clients/blob/master/apps/desktop/src/main/native-messaging.main.ts)
- [KeePassXC-Browser](https://github.com/keepassxreboot/keepassxc-browser)
- [KeePassXC protocol](https://raw.githubusercontent.com/keepassxreboot/keepassxc-browser/develop/keepassxc-protocol.md)
- [KeePassXC Getting Started](https://keepassxc.org/docs/KeePassXC_GettingStarted#_browser_integration)
- [1Password browser-app support](https://support.1password.com/connect-1password-browser-app/)
- [Chrome Enterprise direct-launch policy](https://chromeenterprise.google/policies/native-hosts-executables-launch-directly/)
- [Eric Lawrence native messaging reliability](https://textslashplain.com/2023/03/16/improving-native-message-host-reliability-on-windows/)
- [Native messaging distribution discussion](https://stackoverflow.com/questions/45568151/how-to-distribute-a-native-messaging-host-with-chrome-extension)

### Sibling research notes
- [Privacy, security, legal/compliance, and trust requirements](./privacy-security-compliance.md)
- [Data models and architecture for a cross-domain user context store](./profile-data-model-extensibility.md)
