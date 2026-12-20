# Chrome/Chromium Extension Platform Architecture and DOM Interaction Mechanics for a Form Autofill Extension

*Research notes current as of 21 December 2026. Focus: Manifest V3 extensions on Chrome/Chromium desktop; companion app/context store assumed. This is research, not legal advice or a substitute for testing on current Chrome/Edge/Brave builds.*

**Product assumption:** a Chrome/Chromium extension plus a local companion app that stores résumés, work history, and application answers and fills third-party job-application, admissions, and similar forms with a human in the loop. The extension must work across iframes, shadow DOM, SPAs, framework-controlled inputs, and custom widgets; must never silently submit; and must minimize data exposed to the page.

---

## 1. Architecture at a Glance

### Takeaway
Manifest V3 is an event-driven platform: a terminate-able service worker owns privileged state and coordination; isolated-world content scripts own page DOM work; extension pages (side panel, popup, options) own trusted UI; offscreen documents own DOM APIs unavailable to the service worker; and the debugger API is the only practical path to browser-trusted synthetic input. The robust form-filler is therefore a small orchestrator plus page adapters, with a side-panel review surface and a strictly limited debugger fallback.

### Cited Findings

- **Service worker state is ephemeral.** Chrome terminates an idle service worker after 30 seconds of inactivity; an incoming event, extension API call, or active connection resets the timer. A single event/API call is allowed at most 5 minutes; a `fetch()` response must arrive within 30 seconds. An active WebSocket (Chrome 116+), messages sent over a long-lived port (Chrome 114+), native-messaging connection (Chrome 105+), and active debugger session (Chrome 118+) keep it alive. [Service worker lifecycle](https://developer.chrome.com/docs/extensions/develop/concepts/service-workers/lifecycle)
- **Alarms have a 30-second floor.** Chrome 120 reduced the minimum alarm granularity from 60 seconds to 30 seconds; MDN repeats that `delayInMinutes`/`periodInMinutes` below 0.5 fires after or every 30 seconds and warns. Alarms are cleared when the browser restarts unless `persistAcrossSessions` (Chrome 150+) is used. [Chrome 120 extensions changes](https://developer.chrome.com/blog/chrome-120-beta-whats-new-for-extensions); [MDN alarms.create](https://developer.mozilla.org/en-US/docs/Mozilla/Add-ons/WebExtensions/API/alarms/create); [chrome.alarms](https://developer.chrome.com/docs/extensions/reference/api/alarms)
- **The service worker has no DOM/window.** Use offscreen documents for DOM, clipboard, audio, or media reasons; offscreen documents have access only to `chrome.runtime` extension APIs, are limited to one per profile (split incognito profiles are separate), and are static HTML pages. `AUDIO_PLAYBACK` documents close 30 seconds after audio stops; other documented reasons have no lifetime limit. [chrome.offscreen](https://developer.chrome.com/docs/extensions/reference/api/offscreen)
- **Content scripts run in an isolated world by default.** They share the page DOM but have separate JavaScript globals and prototypes; accessible extension APIs include `chrome.dom`, `chrome.i18n`, `chrome.storage`, and `chrome.runtime` (`connect`, `getManifest`, `getURL`, `id`, `onConnect`, `onMessage`, `sendMessage`). `world: "MAIN"` scripts run in the page's JavaScript environment, have no extension APIs, and are subject to page CSP. [Content scripts](https://developer.chrome.com/docs/extensions/develop/concepts/content-scripts)
- **`userScripts` is a separate, CSP-exempt world.** Chrome 120+ exposes the `userScripts` API, gated by the `"userScripts"` permission plus host permissions. Pre-Chrome 138 required Developer Mode; Chrome 138+ uses a user-facing "Allow User Scripts" toggle. The `USER_SCRIPT` world is exempt from the page's CSP. `execute()` arrived in Chrome 135 and `worldId` in Chrome 133. [chrome.userScripts](https://developer.chrome.com/docs/extensions/reference/api/userScripts)
- **Messaging is JSON-serialized, not structured-clone.** Messages are serialized to JSON, so `undefined` becomes `null`, and objects such as `File`, `ArrayBuffer`, and DOM nodes do not survive. The maximum message size is 64 MiB. One-time messages use `runtime.sendMessage`/`tabs.sendMessage`; long-lived channels use `runtime.connect`/`tabs.connect` ports. [Messaging](https://developer.chrome.com/docs/extensions/develop/concepts/messaging)
- **Side panel is a first-class extension page.** Chrome 114+ provides the `sidePanel` API and `"sidePanel"` permission. `side_panel.default_path` sets the document; per-tab `setOptions` can choose a path and enable/disable the panel; `setPanelBehavior({openPanelOnActionClick:true})` opens it from the toolbar action. `sidePanel.open()` (Chrome 116+) requires a user gesture. A global side panel persists across tab navigation; `close()` arrived in Chrome 141 with `onOpened`/`onClosed` events. Side-panel documents have full extension API access and are not subject to page CSP. [chrome.sidePanel](https://developer.chrome.com/docs/extensions/reference/api/sidePanel)
- **Permissions determine reach and install warnings.** `host_permissions` and `optional_host_permissions` grant host access; `"activeTab"` shows no warning and grants temporary main-frame-origin access after a user invocation, revoked on cross-origin navigation. `<all_urls>`, `*://*/*`, and `https://*/*` trigger "Read and change all your data on all websites"; a specific host triggers "Read and change your data on example.com". [Declare permissions](https://developer.chrome.com/docs/extensions/develop/concepts/declare-permissions); [activeTab](https://developer.chrome.com/docs/extensions/develop/concepts/activeTab); [Permissions list](https://developer.chrome.com/docs/extensions/reference/permissions-list)
- **Manifest V2 is being retired.** Chrome disabled MV2 extensions with a re-enable path on March 31, 2025, disabled them everywhere on Chrome 138 (July 24, 2025), removed the enterprise re-enable policy in Chrome 139, and removed all remaining MV2 extensions from the Chrome Web Store on August 31, 2026. [MV2 deprecation timeline](https://developer.chrome.com/docs/extensions/develop/migrate/mv2-deprecation-timeline)
- **`chrome.debugger` is powerful and visibly intrusive.** The `"debugger"` permission displays "Access the page debugger backend" and "Read and change all your data on all websites." While attached, Chrome shows an infobar in every browser window; the user dismisses it by clicking Cancel, which ends the session. A tab can have only one debugger client, and DevTools conflicts. CDP `Input.dispatchKeyEvent`/`Input.dispatchMouseEvent` produce browser-trusted input. [chrome.debugger](https://developer.chrome.com/docs/extensions/reference/api/debugger)
- **Closed shadow roots are reachable from extension code.** `chrome.dom.openOrClosedShadowRoot(element)` (Chrome 88+, no separate permission documented) returns an open or closed shadow root. [chrome.dom](https://developer.chrome.com/docs/extensions/reference/api/dom)
- **Extension pages cannot run remote or inline script.** MV3 enforces a strict extension-page CSP; remote scripts, `eval`, `new Function`, inline scripts, and `javascript:` URLs are blocked. The documented remote-execution exceptions are the Debugger API and the User Scripts API, both still subject to Chrome Web Store user-data policy. [Stay secure](https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure); [MV3 remote code](https://developer.chrome.com/docs/extensions/develop/migrate/remote-hosted-code); [MV3 requirements](https://developer.chrome.com/docs/webstore/program-policies/mv3-requirements)

### Inferences

- The natural architecture is:
  - **Service worker:** orchestration, context-store access (via native messaging), permission checks, message validation, job queue, alarms, and telemetry policy.
  - **Content script (isolated world):** scanning, field classification, fill adapters, overlays, MutationObserver, and post-fill verification.
  - **Side panel:** review/edit/confirm UI, profile selection, field mapping, progress and error display; full extension APIs; not affected by page CSP or page CSS.
  - **Options/onboarding page:** consent, privacy disclosure, permission requests, companion pairing.
  - **Offscreen document:** clipboard read/write or DOM parsing only; no user-facing UI.
  - **Companion app:** encrypted durable store and OS keychain; native messaging boundary; never exposed directly to content scripts.
  - **Optional MAIN-world script:** only for page-specific APIs that cannot be reached from an isolated world; never for PII or privileged logic.
- The side panel is the best primary review surface for a multi-field autofill because it survives navigation, is not readable or styleable by the page, and can call all extension APIs. A popup is unsuitable for multi-step confirmation because it closes on blur.
- Prefer closed-shadow-DOM inline affordances for "fill this form" hints and a side panel for confirmation. Do not put the full profile or sensitive answers into a page-embedded overlay; page scripts can read anything rendered in the page DOM (except closed-shadow internals, and other extensions can still use `chrome.dom`).
- `activeTab` plus optional host permissions is the least-friction permission model for an on-demand filler. Broad host permissions should be a deliberate fallback for multi-page ATS flows, with explicit onboarding explanation and review preparation.
- Treat the debugger path as an explicit "advanced/compatibility" mode for widgets that reject untrusted events, not as the default fill engine. It imposes a visible warning bar, security exposure, and review risk.
- Build a browser abstraction layer from the start. Chrome-first is reasonable, but Edge, Brave, Arc, Firefox, and Safari differ in side-panel support, background execution, and extension APIs.

### Gaps

- No benchmark data is available here for the real-world share of forms that reject synthetic events; test against target ATS/admissions platforms.
- The exact Chrome Web Store review scrutiny for `debugger` in an autofill extension is not documented as a deterministic rule; treat it as a review-risk judgment.
- Chrome Android extension support is out of scope for this brief and not assumed.

---

## 2. MV3 Runtime Architecture

### 2.1 Service Worker Lifecycle

#### Takeaway
Design every event handler as if it runs in a fresh process: initialize lazily, persist only to storage or a backend, make handlers idempotent, and never rely on timers or in-memory queues surviving for more than 30 seconds.

#### Cited Findings

- Chrome terminates an idle worker after 30 seconds of inactivity. Incoming events and extension API calls reset the idle timer; a single request can run up to 5 minutes; a `fetch()` response must arrive within 30 seconds. [Service worker lifecycle](https://developer.chrome.com/docs/extensions/develop/concepts/service-workers/lifecycle)
- Chrome 105 added native messaging as a keepalive; Chrome 114 made sending a message on a long-lived port reset the timer (opening the port alone does not); Chrome 116 added WebSocket activity; Chrome 118 added active debugger sessions. [Service worker lifecycle](https://developer.chrome.com/docs/extensions/develop/concepts/service-workers/lifecycle)
- Chrome 120 reduced the minimum alarm interval to 30 seconds; alarms persist across browser restarts only when created with `persistAcrossSessions: true` on Chrome 150+. [Chrome 120 extensions changes](https://developer.chrome.com/blog/chrome-120-beta-whats-new-for-extensions); [chrome.alarms](https://developer.chrome.com/docs/extensions/reference/api/alarms)
- The service worker has no DOM, no `window`, and no `localStorage`. Use `chrome.storage`, `IndexedDB` (available in workers), or a native host for durable state. [Service worker lifecycle](https://developer.chrome.com/docs/extensions/develop/concepts/service-workers/lifecycle)
- Extension service workers do not support `setTimeout`/`setInterval` reliably for long delays because the worker may be terminated first; use `chrome.alarms` for anything at or above 30 seconds. [Service worker lifecycle](https://developer.chrome.com/docs/extensions/develop/concepts/service-workers/lifecycle)

#### Inferences

- Model long-running autofill work as an explicit job: persist job state (step, field results, user choices) in `chrome.storage.session` or `local`; each message handles one unit; alarms drive retries/timeouts; on worker restart, resume from storage.
- Do not keep the worker permanently alive with WebSocket/port tricks unless there is a real need; Chrome actively discourages indefinite keepalive and it burns resources.
- Put token refresh, profile sync, and scheduled retry on alarms. Refresh tokens should live in the companion app or encrypted storage, not in worker globals.
- Use `runtime.onInstalled`/`onStartup` for migrations, but tolerate `onInstalled` not being the only initialization path.
- A port disconnect does not mean the page is gone; it may mean the worker restarted. Reconnect and advertise a session ID so the content script and side panel can reattach.

#### Gaps

- The alarms reference page historically said "at most once every second" while Chrome 120 release notes and MDN say 30 seconds; treat 30 seconds as the authoritative floor and verify on the target Chrome version.
- Exact service-worker lifetime behavior can change across Chrome channels; re-test after Chrome upgrades.

### 2.2 Messaging, State, and Storage

#### Takeaway
Use one-time messages for stateless RPC, ports only for an actively streaming interaction, and validate every sender and payload. Store only the minimum state needed for recovery; never send durable PII to content scripts or put secrets in page-readable storage.

#### Cited Findings

- Runtime messaging uses JSON serialization; `File`, `ArrayBuffer`, `Map`, and similar values are not preserved. The maximum message size is 64 MiB. [Messaging](https://developer.chrome.com/docs/extensions/develop/concepts/messaging)
- `runtime.onMessage` receives a `MessageSender` with `id`, `url`, `origin`, `tab`, `frameId`, `documentId`, `documentLifecycle`, and `nativeApplication`/`tlsChannelId` fields; validate `sender.id`, `sender.url`/`origin`, and frame identity rather than trusting payload claims. [runtime.MessageSender](https://developer.chrome.com/docs/extensions/reference/api/runtime#type-MessageSender)
- One-time requests use `runtime.sendMessage` (to extension contexts) or `tabs.sendMessage` with an optional `frameId` (to a content script). Long-lived connections use `runtime.connect`/`tabs.connect`; a `Port` has `postMessage`, `disconnect`, `onMessage`, and `onDisconnect`. [Messaging](https://developer.chrome.com/docs/extensions/develop/concepts/messaging)
- `externally_connectable` is required for web pages to message an extension. External messages arrive on `runtime.onMessageExternal`; validate `sender.origin` and allow-list actions. [Messaging](https://developer.chrome.com/docs/extensions/develop/concepts/messaging)
- Native messaging has a 1 MB limit for messages from the native host to Chrome and 64 MiB for messages from Chrome to the host; the native host manifest must list exact `allowed_origins`. Content scripts cannot call native messaging directly. [Native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- `storage.local` has a 10 MB quota (5 MB before Chrome 114); `storage.session` has a 10 MB quota (1 MB before Chrome 112); `storage.sync` has roughly 100 KB total, 8 KB per item, 120 writes/minute, 1,800 writes/hour, and 512 items. [chrome.storage](https://developer.chrome.com/docs/extensions/reference/api/storage)
- `storage.session` is cleared when the extension is disabled, reloaded, updated, or the browser restarts, and is not exposed to content scripts by default; `setAccessLevel()` controls exposure. `storage.local` and `storage.sync` are exposed to content scripts by default. [chrome.storage](https://developer.chrome.com/docs/extensions/reference/api/storage)
- `storage.sync` is not appropriate for secrets or sensitive personal data; extension storage is not encrypted at rest. [Stay secure](https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure); [chrome.storage](https://developer.chrome.com/docs/extensions/reference/api/storage)

#### Inferences

- Use `storage.session` for in-flight fill jobs, ephemeral selection state, and non-durable UI state. Use `local` only for preferences, cacheable non-sensitive metadata, and feature flags. Put durable PII in the companion app's encrypted store, not in extension storage.
- Because messages are JSON-only, never send `File` objects over runtime messaging. Send a small descriptor (filename, MIME type, size, content hash) and either reconstruct the `File` from base64 chunks in the content script or read bytes from an extension URL/storage only when the user explicitly authorizes the upload.
- Chunk large payloads well below 64 MiB and add per-chunk sequence IDs; do not rely on one giant profile message.
- Validate every message with a strict schema: action allow-list, expected tab/frame/document, data types, size limits, and authorization (is the sender the side panel, a content script in the expected tab, or an external page?). Return structured errors rather than throwing across the boundary.
- Prefer request/response with a correlation ID over a long-lived port, because ports disconnect when the worker restarts. Use ports only for a visible, ongoing interaction such as streaming scan progress.

#### Gaps

- The 1 MB/64 MiB native-messaging limits are documented but the framing/behavior under reconnect is not covered here; an independent implementation should test large payloads and host crashes.
- Exact `storage.session` exposure defaults may change; explicitly call `setAccessLevel()` and test.

### 2.3 Offscreen Documents, Side Panel, Action Popup, and Options

#### Takeaway
Use the side panel for review and confirmation, the offscreen document only for headless DOM/clipboard/media tasks, and the action popup only for lightweight shortcuts. Do not build an autofill workflow around a popup that disappears on blur.

#### Cited Findings

- Offscreen documents are created with `chrome.offscreen.createDocument({url, reasons, justification})`; only `chrome.runtime` extension APIs are available; one offscreen document exists per profile (normal and split incognito are separate); only static HTML is allowed. [chrome.offscreen](https://developer.chrome.com/docs/extensions/reference/api/offscreen)
- The documented offscreen reasons include `AUDIO_PLAYBACK`, `BLOBS`, `CLIPBOARD`, `DOM_PARSER`, `DOM_SCRAPING`, `GEOLOCATION`, `IFRAME_SCRIPTING`, `LOCAL_STORAGE`, `MATCH_MEDIA`, `USER_MEDIA`, and `WEB_RTC`. `AUDIO_PLAYBACK` closes after 30 seconds without audio; other reasons have no documented lifetime limit. `runtime.getContexts()` (Chrome 116+) and `hasDocument()` (Chrome 150+) help manage existence. [chrome.offscreen](https://developer.chrome.com/docs/extensions/reference/api/offscreen)
- Side panel requires the `"sidePanel"` permission and a `side_panel.default_path`; `setOptions({tabId, path, enabled})` customizes per tab; `setPanelBehavior({openPanelOnActionClick:true})` opens it when the action icon is clicked; `sidePanel.open()` requires a user gesture; `close()` and `onOpened`/`onClosed` are Chrome 141/142+. [chrome.sidePanel](https://developer.chrome.com/docs/extensions/reference/api/sidePanel)
- Side-panel pages are extension pages and have full extension API access; they are not subject to the host page's CSP. [chrome.sidePanel](https://developer.chrome.com/docs/extensions/reference/api/sidePanel)
- The action popup is a small extension page tied to the toolbar button; it closes when the user clicks elsewhere. `action.onClicked` does not fire if a popup is configured. [chrome.action](https://developer.chrome.com/docs/extensions/reference/api/action)
- Options pages (`options_page`/`options_ui`) and extension tabs provide full-page UI for onboarding, privacy disclosures, and permissions. [Options page](https://developer.chrome.com/docs/extensions/develop/ui/options-page)

#### Inferences

- Primary flow: toolbar action opens the side panel; the panel shows the detected form summary, proposed mappings, confidence, sensitive-field warnings, and a "Fill selected fields" button. The content script never fills without an explicit action from the panel or an in-page user gesture.
- Use offscreen only when the service worker truly needs a DOM API, such as parsing clipboard HTML or reading a file's bytes for an upload. Do not use offscreen for UI or as a persistent database.
- For inline "fill this form" affordances, use a closed-shadow-DOM element injected by the content script. For anything involving PII display, move the user to the side panel.
- Avoid depending on `sidePanel` in Arc (unsupported) and unverified Chromium variants; feature-detect and fall back to an extension tab or popup-based flow.

#### Gaps

- Edge and Brave side-panel API support was not independently verified in this research; feature-detect `chrome.sidePanel` and test each target browser.
- Side-panel persistence across navigation and tab switching is documented at a high level, but per-tab path/state behavior should be tested in the target Chrome version.

### 2.4 Scheduling and Navigation Observation

#### Takeaway
Use alarms for scheduled work, `webNavigation` plus content-script navigation events for SPA detection, and MutationObserver for dynamic DOM. Do not assume `tabs.onUpdated` or a single page load event is sufficient for modern apps.

#### Cited Findings

- `chrome.webNavigation` event order for a normal navigation is `onBeforeNavigate` → `onCommitted` → `onDOMContentLoaded` → `onCompleted`; `onHistoryStateUpdated` fires for `history.pushState`/`replaceState` without a full document load. [chrome.webNavigation](https://developer.chrome.com/docs/extensions/reference/api/webNavigation)
- On bfcache restore, `webNavigation.onDOMContentLoaded` is not fired; pages can listen to the window `pageshow` event, which carries `event.persisted`. [chrome.webNavigation](https://developer.chrome.com/docs/extensions/reference/api/webNavigation); [MDN pageshow](https://developer.mozilla.org/en-US/docs/Web/API/Window/pageshow_event)
- The Navigation API (`window.navigation`) is Baseline 2026 and newly available in January 2026; it fires `navigate` for same-document navigations, but not for the initial page load, and it is single-frame and same-origin-entry oriented. [MDN Navigation API](https://developer.mozilla.org/en-US/docs/Web/API/Navigation_API)
- `chrome.alarms` is the supported timer that survives service-worker termination; minimum period is 30 seconds. [chrome.alarms](https://developer.chrome.com/docs/extensions/reference/api/alarms)
- `MutationObserver` observes DOM mutations (`childList`, `subtree`, `attributes`, `characterData`) and batches records asynchronously; it does not cross shadow-root or iframe boundaries. [MDN MutationObserver](https://developer.mozilla.org/en-US/docs/Web/API/MutationObserver)

#### Inferences

- Maintain a per-tab scan state keyed by `tabId`/`frameId`/`documentId`; invalidate it on `webNavigation.onCommitted`, `onHistoryStateUpdated`, `onCompleted`, and on content-script `pageshow`/`popstate`/Navigation API events.
- In content scripts, listen for `pageshow` (including `persisted`), `popstate`, `hashchange`, and the Navigation API `navigate` event where available; debounce and re-scan when the route changes.
- Use `MutationObserver` with a bounded subtree and a debounce (for example, wait for quiet after mutations) rather than re-scanning on every mutation. Disconnect observers when the tab navigates or the content script is disabled.
- Keep a tab-level "already filled" map so SPA re-renders do not overwrite user edits or refill the same field repeatedly.
- Use `webNavigation` only if the extension has the permission and a clear need; content-script events may suffice for many flows and avoid extra permission warnings.

#### Gaps

- The exact relationship between `webNavigation` events and bfcache restore in current Chrome versions should be tested; the docs state `onDOMContentLoaded` is skipped on restore.
- Navigation API behavior in cross-origin iframes and with framework routers is not fully covered by the fetched docs; test.

### 2.5 Script Injection, Worlds, and User Scripts

#### Takeaway
Default to isolated-world content scripts. Use MAIN-world injection only for narrow page-API access, and use `userScripts` only if the product truly supports user-authored scripts. Never use either as a bypass for CSP or as a place to handle secrets.

#### Cited Findings

- Manifest content scripts support `matches`, `exclude_matches`, `include_globs`, `exclude_globs`, `all_frames`, `match_about_blank`, `match_origin_as_fallback`, `run_at` (`document_start`, `document_end`, `document_idle`), and `world` (`ISOLATED` default, `MAIN` Chrome 111+). [Content scripts](https://developer.chrome.com/docs/extensions/develop/concepts/content-scripts)
- Isolated-world content scripts have access to `chrome.dom`, `chrome.i18n`, `chrome.storage`, and `chrome.runtime` (`connect`, `getManifest`, `getURL`, `id`, `onConnect`, `onMessage`, `sendMessage`). They do not have access to other extension APIs such as `chrome.tabs` or `chrome.scripting`. [Content scripts](https://developer.chrome.com/docs/extensions/develop/concepts/content-scripts)
- MAIN-world scripts have access to the page's JavaScript objects, are subject to the page's CSP, and do not get extension APIs. [Content scripts](https://developer.chrome.com/docs/extensions/develop/concepts/content-scripts)
- `chrome.scripting.executeScript` supports `world: "MAIN"`/`"ISOLATED"`, `allFrames`, `frameIds`, `files`, `func`, `args`, `injectImmediately`, and CSS insertion; it requires the `"scripting"` permission plus host permission or `activeTab`. [chrome.scripting](https://developer.chrome.com/docs/extensions/reference/api/scripting)
- `chrome.userScripts` requires `"userScripts"` plus host permissions. Chrome 138+ uses the user-facing "Allow User Scripts" toggle instead of the earlier Developer Mode requirement. The `USER_SCRIPT` world is exempt from page CSP. [chrome.userScripts](https://developer.chrome.com/docs/extensions/reference/api/userScripts)
- Content scripts' own code is not subject to the page's CSP, but inline scripts, `eval`, and page-loaded resources injected into the page are constrained by CSP/MV3 policy. Extension pages cannot use remote or inline script. [Content scripts](https://developer.chrome.com/docs/extensions/develop/concepts/content-scripts); [Stay secure](https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure)
- Content scripts have been subject to the page's CORS/same-origin policy for `fetch()` since Chrome 85; cross-origin requests should be made from the service worker with host permissions. [Content scripts](https://developer.chrome.com/docs/extensions/develop/concepts/content-scripts)

#### Inferences

- Put field detection, mapping, and fill adapters in isolated-world content scripts. Use a tiny MAIN-world bridge only when a page exposes a necessary object (for example, a framework instance) and the benefit justifies the security risk. Communicate with the bridge via validated DOM events or `window.postMessage` with a nonce; never pass PII through it.
- Avoid `eval`, `new Function`, and dynamic script injection entirely. If page-specific code is needed, bundle it and inject it with `scripting.executeScript`.
- `userScripts` is probably out of scope for a mainstream autofill extension: it exposes arbitrary code execution, requires extra permissions and user toggles, and adds policy/review complexity. Revisit only if the product explicitly supports user-authored extraction/mapping scripts.
- Because content scripts are subject to page CORS, fetch the user's profile from the companion app through the service worker; do not have content scripts call a remote API directly.

#### Gaps

- Whether page Trusted Types can block DOM sinks in Chrome's isolated worlds is not settled by primary Chrome documentation; see Section 5.
- Exact MV3 CSP enforcement inside content scripts versus extension pages should be tested with the target Chrome version; do not assume `eval` is available in content scripts.

### 2.6 Debugger and Trusted Input

#### Takeaway
The debugger API is the only reliable browser-native way to generate trusted keyboard/mouse events from an extension. It is also highly visible, powerful, and review-sensitive; use it only as an explicit fallback for widgets that reject synthetic events.

#### Cited Findings

- The `"debugger"` permission grants access to `chrome.debugger` and shows the warnings "Access the page debugger backend" and "Read and change all your data on all websites." [Permissions list](https://developer.chrome.com/docs/extensions/reference/permissions-list)
- While a debugger is attached, Chrome displays an infobar in every browser window; the user must click Cancel to end the session. A tab can have only one debugger client; DevTools and other extensions conflict. [chrome.debugger](https://developer.chrome.com/docs/extensions/reference/api/debugger)
- The API exposes Chrome DevTools Protocol domains; `Input.dispatchKeyEvent` and `Input.dispatchMouseEvent` are the documented way to send keyboard and mouse input. [chrome.debugger](https://developer.chrome.com/docs/extensions/reference/api/debugger)
- A Chromium extensions group thread (including a Chrome team member) indicates that using the debugger for browser automation is an accepted use, subject to policy and user experience considerations. [Chromium extensions discussion](https://groups.google.com/a/chromium.org/g/chromium-extensions/c/rAnE8u8ylZ4)
- The Chrome Web Store's MV3 remote-code policy names the Debugger API and User Scripts API as the documented remote-execution exceptions; they remain subject to user-data and permissions policies. [MV3 requirements](https://developer.chrome.com/docs/webstore/program-policies/mv3-requirements)

#### Inferences

- Default fill path: native setters plus DOM events, with verification. Use the debugger only when a widget ignores untrusted events and the user explicitly authorizes "compatibility input" for that site.
- Always show a clear explanation before attaching, attach for the shortest possible time, detach in a `finally` path, and never hide or suppress the warning bar (it cannot be hidden).
- Do not use the debugger to read page content or bypass authentication/CAPTCHA; scope it to input dispatch on the active form.
- Because only one debugger client can attach per tab, handle attach failures gracefully and tell the user to close DevTools or another debugger.
- Review privacy/security implications for the companion app: debugger sessions can see page data; keep the automation logic local and constrained.

#### Gaps

- Exact CWS review criteria for debugger-enabled autofill are not published; a pre-submission conversation with CWS support is advisable.
- Trusted input via CDP does not guarantee that a framework will accept a value if its own validation or async state rejects it; verification is still required.

### 2.7 Extension Pages, CSP, Web-Accessible Resources, and Iframe Embedding

#### Takeaway
Keep extension UI inside extension pages (side panel or closed-shadow overlay) and avoid embedding extension content in page iframes unless necessary. If an iframe is unavoidable, use an extension-packaged outer frame and test page CSP behavior on each target site and browser.

#### Cited Findings

- MV3 extension pages are subject to a strict CSP that cannot be relaxed to allow remote or inline scripts; extension functionality must be bundled. [Stay secure](https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure); [MV3 remote code](https://developer.chrome.com/docs/extensions/develop/migrate/remote-hosted-code)
- `web_accessible_resources` defaults to no resources being accessible to web pages; declarations can limit by `resources`, `matches`, and `extension_ids`, and `use_dynamic_url` mitigates static extension fingerprinting. [web_accessible_resources](https://developer.chrome.com/docs/extensions/reference/manifest/web-accessible-resources)
- Content-script-injected extension iframes can initially bypass the host page's `frame-src` CSP because content scripts are privileged, but subsequent in-frame navigations/reloads can be blocked by the page CSP. Wrapping the content in an outer iframe served from the extension is the commonly reported workaround. [Crunchbase engineering write-up](https://about.crunchbase.com/blog/create-chrome-extension-sidebar); [Stack Overflow discussion](https://stackoverflow.com/questions/24641592/injecting-iframe-into-page-with-restrictive-content-security-policy)
- A W3C WebExtensions community issue reports that Chrome/Edge allow an isolated world to navigate a frame to a URL that violates the page's `frame-src`, while Firefox/Safari block it; subsequent navigations from the framed document comply unless initiated by the content script again. [W3C WebExtensions issue #982](https://github.com/w3c/webextensions/issues/982)
- A community extension build guide states that a content-script-injected extension page iframe is unaffected by host page `frame-src`, while a page-injected third-party frame is subject to the page CSP. [CRXJS content scripts guide](https://crxjs.dev/concepts/content/)
- HTTPS pages block mixed HTTP iframes; a page's own `X-Frame-Options`/`frame-ancestors` policy can also prevent an external site from being framed. [Stack Overflow discussion](https://stackoverflow.com/questions/24641592/injecting-iframe-into-page-with-restrictive-content-security-policy)

#### Inferences

- Primary UI should be the side panel or a closed-shadow-DOM overlay. Page `frame-src`, `script-src`, `style-src`, and Trusted Types cannot break an extension page.
- If an iframe is required, inject an outer iframe whose `src` is an extension page (`chrome-extension://...`), declared in `web_accessible_resources` for the target matches, and let that extension page create any nested frame. This avoids the page being the frame-owner of the nested document and follows the Crunchbase/StackOverflow workaround.
- The outer extension iframe may still be blocked by some page CSPs or browser versions; feature-test and be ready to fall back to a popup/side panel. Do not rely on CSP bypasses as a product requirement.
- Do not attempt to remove or weaken page CSP with `declarativeNetRequest`; it requires broad permissions, is invasive, can break sites, and invites review scrutiny.
- `web_accessible_resources` resources are detectable by pages and other extensions; declare the minimum and prefer `use_dynamic_url` where supported. Do not use WAR to expose profile data.

#### Gaps

- Browser behavior for content-script-injected extension frames under page `frame-src` is inconsistent and documented mainly by community reports and an open W3C issue; re-test on current Chrome/Edge/Brave.
- The external site's own `X-Frame-Options`/`frame-ancestors` and mixed-content rules can defeat any wrapper if the frame needs to load third-party content; this is a separate problem from page CSP.
- Trusted Types behavior for isolated worlds is unresolved; see Section 5.

---

## 3. Content Scripts and Page Integration

### 3.1 Isolated vs MAIN vs USER_SCRIPT Worlds

#### Takeaway
Use the isolated world for nearly everything. It protects extension code from page prototype tampering and page JS from direct access to extension functions, while sharing the DOM. Use MAIN only for page APIs; use USER_SCRIPT only for user-authored scripts.

#### Cited Findings

- Isolated-world content scripts share the DOM with the page but have separate JavaScript globals and prototypes; they can access only a limited set of extension APIs. [Content scripts](https://developer.chrome.com/docs/extensions/develop/concepts/content-scripts)
- MAIN-world content scripts run in the page's JS environment, are subject to page CSP, and have no extension APIs; page scripts can inspect and tamper with them. [Content scripts](https://developer.chrome.com/docs/extensions/develop/concepts/content-scripts)
- The `USER_SCRIPT` world is a separate world exempt from page CSP; it is intended for user scripts and requires the `"userScripts"` permission and host permissions. [chrome.userScripts](https://developer.chrome.com/docs/extensions/reference/api/userScripts)
- The HTML `autocomplete` attribute is a standard vocabulary for semantic field purposes; it provides no API for reading field intent, only an attribute that pages may set. [MDN autocomplete](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Attributes/autocomplete)

#### Inferences

- Treat the isolated world as the trust boundary for extension code, but not for the DOM: the page can still observe and mutate every element the content script touches.
- A MAIN-world bridge is a last resort. If used, expose only well-defined functions, validate every argument, never pass profile data, and assume the page can override any global you use.
- Do not use `window.postMessage` for sensitive data; page scripts can listen to it. Use it only for non-sensitive coordination with a MAIN-world bridge.
- `USER_SCRIPT` is not a security boundary for the extension; user scripts can do arbitrary things and are subject to policy. Keep them out of the default architecture.

#### Gaps

- Chrome's exact behavior for `eval`/`new Function` in content scripts under MV3 CSP is not explicitly documented in the fetched content scripts page; avoid relying on it.
- Cross-world DOM event behavior and object identity should be tested for the specific frameworks in scope.

### 3.2 Frames and Cross-Origin Boundaries

#### Takeaway
Assume a form can live in any frame. Inject into matching frames, identify each frame by `frameId`/`documentId`, traverse cross-origin children via per-frame injection, and never assume the top frame owns the form.

#### Cited Findings

- `all_frames: true` injects a content script into all matching frames, not just the top frame; `match_about_blank` and `match_origin_as_fallback` cover `about:blank` and `data:`/`blob:` frames whose origin is inherited. [Content scripts](https://developer.chrome.com/docs/extensions/develop/concepts/content-scripts)
- A content script in one frame cannot access the DOM of a cross-origin child frame due to the same-origin policy; each frame needs its own injection and host permission. [Content scripts](https://developer.chrome.com/docs/extensions/develop/concepts/content-scripts)
- `chrome.scripting.executeScript` can target `allFrames` or specific `frameIds`; `chrome.webNavigation.getAllFrames` can enumerate frames. [chrome.scripting](https://developer.chrome.com/docs/extensions/reference/api/scripting); [chrome.webNavigation](https://developer.chrome.com/docs/extensions/reference/api/webNavigation)
- Sandboxed iframes without `allow-scripts` cannot execute injected scripts; cross-origin payment iframes require host permissions and per-frame handling. [Content scripts](https://developer.chrome.com/docs/extensions/develop/concepts/content-scripts)
- Payment fields are increasingly embedded in cross-origin iframes (for example, Stripe Elements) for PCI scope reduction; the surrounding page cannot read their DOM and must interact with the provider's frame/API. [Stripe Elements overview](https://docs.stripe.com/payments/elements)

#### Inferences

- Build a frame inventory: top frame + child frames, each with URL/origin, `frameId`, parent `frameId`, and whether the extension can inject. Use `webNavigation.getAllFrames` or a service-worker-coordinated scan.
- Run the same scanner in each injected frame and report field candidates upward with a frame-local ID plus `frameId`/`documentId`. The side panel aggregates candidates; fill commands are routed back to the exact frame.
- Traverse iframes from a frame only when same-origin; for cross-origin children, rely on the child frame's own content script. Do not attempt to reach into a cross-origin `contentDocument` (it is `null`/throws).
- Handle `srcdoc` and `about:blank` frames explicitly; they often host inline forms and inherit the parent origin. Use `match_about_blank`/`match_origin_as_fallback` where appropriate.
- Payment iframes may be cross-origin and have provider-specific requirements; do not store card data. Prefer letting the user fill payment fields manually or use the provider's official integration if authorized.
- Cross-origin frames can have their own CSP and Trusted Types policies; isolated-world content scripts should still work, but injected resources/iframes may not.

#### Gaps

- Exact behavior for `srcdoc`, `blob:`, and sandboxed frames varies; test on target sites.
- No universal API enumerates form fields across all frames; the extension must coordinate per-frame scans.

### 3.3 Shadow DOM and Custom Elements

#### Takeaway
Traverse open shadow roots normally; use `chrome.dom.openOrClosedShadowRoot` for closed roots in Chrome. Remember that events retarget across shadow boundaries and that a closed shadow root is a UI isolation technique, not a security boundary against other extensions.

#### Cited Findings

- `chrome.dom.openOrClosedShadowRoot(element)` (Chrome 88+) returns an open or closed shadow root; no separate permission is documented. [chrome.dom](https://developer.chrome.com/docs/extensions/reference/api/dom)
- `Element.attachShadow()` creates an open or closed shadow root; a closed root is not exposed as `element.shadowRoot` to page scripts. [MDN attachShadow](https://developer.mozilla.org/en-US/docs/Web/API/Element/attachShadow)
- Events crossing a shadow boundary are retargeted; `event.composedPath()` reveals the path for composed events, with closed-root internals hidden from page scripts but visible to code that holds the root. [MDN composedPath](https://developer.mozilla.org/en-US/docs/Web/API/Event/composedPath)
- Shadow DOM does not make data safe from the page if the page can read rendered text or query an open root; OWASP notes that extension-injected PII in the page DOM is readable by page scripts. [OWASP Browser Extension Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Browser_Extension_Vulnerabilities_Cheat_Sheet.html)
- Form-associated custom elements can participate in forms via `ElementInternals`/`formAssociated`; their internal controls may live in shadow DOM and may not emit native form events. [MDN ElementInternals](https://developer.mozilla.org/en-US/docs/Web/API/ElementInternals)

#### Inferences

- Build a recursive DOM walker that traverses:
  - light DOM children;
  - `element.shadowRoot` when open;
  - the root returned by `chrome.dom.openOrClosedShadowRoot(element)` when available (Chrome only);
  - slotted content via `assignedNodes()`/`assignedElements()` when relevant;
  - same-origin iframe documents where accessible (otherwise rely on per-frame injection).
- Do not use `querySelectorAll` alone; it does not pierce shadow roots. Use a bounded depth-first traversal with cycle protection and a node budget.
- For closed shadow roots, try `chrome.dom.openOrClosedShadowRoot` and gracefully degrade if unavailable. Firefox/Safari may not expose closed roots; treat those fields as unsupported.
- For UI isolation, attach a closed shadow root to a host element, use `all: initial`/scoped CSS, and append extension controls inside it. The page can still remove, move, overlay, or style the host, and other extensions with `chrome.dom` can inspect the closed root; assume the page can at least detect the host.
- Listen for `input`/`change` events at the host with capture or inside the shadow root as appropriate; remember retargeting means `event.target` may be the host, not the inner control. Use `composedPath()` and the stored root reference.
- Custom elements may require calling methods, dispatching custom events, or setting properties rather than value attributes. Detect `formAssociated`/`ElementInternals` patterns and fall back to user instruction if the widget does not respond.

#### Gaps

- Closed shadow root access outside Chrome is not standardized; cross-browser behavior needs verification.
- No standard way to introspect a form-associated custom element's internal value/state; adapter work is per component.

### 3.4 SPA Navigation, bfcache, and Dynamic Forms

#### Takeaway
Modern pages do not reload between form steps. Re-scan on route changes, bfcache restores, and significant DOM mutations, but debounce and preserve user edits. Use `webNavigation`, content-script navigation events, and MutationObserver together.

#### Cited Findings

- `webNavigation.onHistoryStateUpdated` fires when a page uses `history.pushState`/`replaceState`; event order and bfcache behavior are documented in the webNavigation API. [chrome.webNavigation](https://developer.chrome.com/docs/extensions/reference/api/webNavigation)
- On bfcache restore, the page's `pageshow` event fires with `persisted: true`; `DOMContentLoaded` is not fired again. [MDN pageshow](https://developer.mozilla.org/en-US/docs/Web/API/Window/pageshow_event)
- The Navigation API's `navigate` event covers same-document navigations, but not the initial load and is single-frame/same-origin-entry scoped; it is newly Baseline in 2026. [MDN Navigation API](https://developer.mozilla.org/en-US/docs/Web/API/Navigation_API)
- `MutationObserver` callbacks receive batches of mutations and do not cross shadow-root or iframe boundaries. [MDN MutationObserver](https://developer.mozilla.org/en-US/docs/Web/API/MutationObserver)
- `Element.checkVisibility()` is a modern visibility check (with options such as `checkVisibilityCSS`); older checks use `getClientRects()`, `offsetParent`, and computed styles. [MDN checkVisibility](https://developer.mozilla.org/en-US/docs/Web/API/Element/checkVisibility)

#### Inferences

- Detection should be layered:
  1. Initial scan at `document_idle` after page load.
  2. Content-script listeners for `pageshow`, `popstate`, `hashchange`, and Navigation API `navigate` (feature-detected).
  3. Service-worker `webNavigation` listeners, if permission is justified.
  4. Debounced MutationObserver on the document and known shadow roots, with a node/mutation budget.
  5. Explicit user "rescan" action in the side panel.
- When a route changes, invalidate previous scan results for that tab/frame, but keep a map of fields the user already approved so an SPA re-render does not silently refill or overwrite user edits.
- On bfcache restore, re-run visibility checks and field discovery because the DOM may be stale and framework state may have changed; do not assume listeners are still attached.
- Do not observe `attributes` on the entire document by default; it is noisy. Observe `childList`/`subtree` and selectively observe `disabled`/`hidden`/`aria-hidden`/`style` where needed.
- Use a short debounce and an idle callback where available; avoid scanning while the user is typing.
- For multi-step forms, treat each step as a new scan but retain prior answers for consistency; never auto-advance or auto-submit.

#### Gaps

- No universal event tells the extension that a framework has finished rendering a step; timeouts plus MutationObserver plus visibility checks are heuristics.
- bfcache behavior differs across Chrome versions and sites with unload handlers; test.
- Navigation API support in embedded frames and some SPAs may lag; keep fallbacks.

---

## 4. DOM and Form-Filling Mechanics

### 4.1 Field Discovery and Classification

#### Takeaway
Use `autocomplete` tokens as the strongest semantic signal, then labels/ARIA/name/id/placeholder/context and heuristics. There is no browser API that classifies a field for autofill; the product must own a versioned field taxonomy, confidence scoring, and user confirmation.

#### Cited Findings

- HTML `autocomplete` defines tokens for person/contact/payment fields, including `name`, `given-name`, `family-name`, `email`, `tel`, `street-address`, `address-line1`-`address-line3`, `address-level1`-`address-level4`, `country`, `postal-code`, `bday`, `sex`, `url`, `photo`, and grouping tokens `section-*`, `shipping`, `billing`. [MDN autocomplete](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Attributes/autocomplete)
- `element.labels` exposes associated `<label>` elements; `aria-label`/`aria-labelledby` provide accessible names; `name`, `id`, `placeholder`, and surrounding text are heuristics only. [MDN labels](https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement/labels)
- `form.elements` lists form-associated controls; custom elements can participate via `ElementInternals` and may not appear as native inputs. [MDN ElementInternals](https://developer.mozilla.org/en-US/docs/Web/API/ElementInternals)
- No public Chrome extension API for Chrome Autofill's internal field-type classifier or predictions was found in the extension API reference; the extension must own its own classification. [Chrome extension API reference](https://developer.chrome.com/docs/extensions/reference/api/)
- Native controls expose `disabled`, `readOnly`, `hidden`, `inert`, `aria-hidden`, `validity`, and computed visibility; `checkVisibility()` provides a standardized visibility check. [MDN checkVisibility](https://developer.mozilla.org/en-US/docs/Web/API/Element/checkVisibility)

#### Inferences

- Build a classification pipeline:
  1. `autocomplete` token (highest confidence) mapped through a versioned table (including `shipping`/`billing`/`section-*` prefixes).
  2. Explicit label/ARIA name (`labels`, `aria-label`, `aria-labelledby`, `title`) matched to a controlled vocabulary and synonyms.
  3. `name`/`id`/`placeholder`/`data-*` heuristics with negative signals.
  4. Surrounding text/fieldset/legend/step context for things like "Work authorization", "Salary expectation", "Start date".
  5. User confirmation in the side panel; learn per-site mappings only with consent.
- Exclude or down-rank:
  - password fields, OTP/verification-code fields, search boxes, coupon/promo fields, login/registration fields, and fields labeled "captcha"/"security code" unless the user explicitly maps them;
  - hidden, `aria-hidden`, `inert`, disabled, read-only, or zero-size fields (check `checkVisibility()` and computed styles);
  - honeypot fields that look like normal fields but are hidden/offscreen; filling them can trigger anti-bot defenses.
- Build a confidence score and show it in the review UI. Never fill low-confidence or sensitive fields automatically.
- Handle repeated sections (work history, education, references) with occurrence indices and section context; avoid mapping the second "Company" field to the first job.
- Respect `autocomplete="off"`/`"n/a"` as a signal, but note that browsers may ignore it and it is not a security control; decide product behavior transparently.
- For `<select>`, inspect options and choose by label/value; for radio groups, group by `name` and choose matching label. Do not choose the first option blindly.
- For date fields, determine expected format from `type`, `placeholder`, `pattern`, `min`/`max`, and localization; if ambiguous, ask the user rather than guessing.

#### Gaps

- No standard taxonomy for job-application-specific or admissions-specific intents; the companion data model must define custom field types and synonyms.
- Field detection on dynamic/obfuscated class names and canvas-based UIs is fundamentally heuristic; measure and expose failures.
- Anti-bot/honeypot behavior is site-specific; no comprehensive public list exists.

### 4.2 Native Inputs and Event Sequencing

#### Takeaway
Set native controls through their prototype setters, then dispatch the events the framework listens to, and verify the resulting value. A direct `.value =` assignment can fail in React and other controlled components, and an event without the right bubbles/composed flags may never reach the listener.

#### Cited Findings

- React controlled inputs override the `value` property; the widely cited fix is to call the native prototype setter (`HTMLInputElement.prototype`/`HTMLTextAreaElement.prototype`) and dispatch a bubbling `input` event. Direct `.value` assignment uses React's overridden setter and does not update React state. [Stack Overflow answer](https://stackoverflow.com/questions/23892547/what-is-the-best-way-to-trigger-change-or-input-event-in-react-js); [React input docs](https://react.dev/reference/react-dom/components/input)
- `InputEvent` supports `inputType`, `data`, `isComposing`, and `dataTransfer`; `beforeinput` fires before the DOM is modified, and `input` fires after. [MDN InputEvent](https://developer.mozilla.org/en-US/docs/Web/API/InputEvent)
- `change` fires when the value is committed (for text inputs, typically on blur) and is the primary event for `<select>`, checkbox, and radio controls; `input` fires on each value change. [MDN HTMLElement change event](https://developer.mozilla.org/en-US/docs/Web/API/HTMLElement/change_event)
- `HTMLInputElement` exposes `value`, `defaultValue`, `checked`, `defaultChecked`, `indeterminate`, `validity`, and `setRangeText`; `showPicker()` opens the native picker and requires transient user activation. [MDN HTMLInputElement](https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement); [MDN showPicker](https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement/showPicker)
- `Element.checkVisibility()` and computed style checks help determine whether a control is actually visible; `disabled`, `readOnly`, `hidden`, and `inert` prevent user interaction. [MDN checkVisibility](https://developer.mozilla.org/en-US/docs/Web/API/Element/checkVisibility)

#### Inferences

- Standard fill recipe for text-like inputs:
  1. Check eligibility (visible, enabled, editable, not sensitive-excluded).
  2. Focus the element (and scroll into view only if the product wants to show progress).
  3. Call the native value setter from the element's prototype chain.
  4. Dispatch `beforeinput` only if the framework is known to need it (some editors require it); then dispatch a bubbling, composed `input` event with `InputEvent`/`inputType: "insertText"` where supported.
  5. For selects/checkboxes/radios or controls that commit on change, dispatch `change` (bubbles).
  6. Blur only when the page's behavior expects it; blurring can trigger validation or close dropdowns.
  7. Wait a tick (microtask/animation frame) and read the value/state back.
- For checkboxes/radios, set `checked` through the native setter, then dispatch `change`; do not use `.click()` unless the product wants to trigger the full click path, because it can toggle unexpectedly or open UI. For some components, `click()` is required; detect and verify.
- For `<select>`, set `value` via the native setter (or `selectedIndex` for option by label), then dispatch `input` and `change`. Handle multiple-select arrays by setting `option.selected`.
- For date/time/number/color inputs, use the control's expected value format (`YYYY-MM-DD`, `HH:mm`, numeric string); validate with `validity`; avoid `showPicker()` unless you have a real user gesture.
- Dispatch `input` and `change` for maximum compatibility, but beware duplicate handling in apps that listen to both; verify and avoid retrying blindly.
- Preserve undo where possible: native setters plus `InputEvent` behave better than replacing `innerHTML`.

#### Gaps

- Exact event sequences required by every framework/widget are not standardized; maintain adapters and test.
- Some sites listen to `keydown`/`keyup`/`beforeinput` rather than `input`; synthetic keyboard events are untrusted and may not produce text insertion. Use native setters or the debugger fallback.
- The Trusted Types interaction with setting DOM properties and event dispatch needs testing on TT-enforcing sites.

### 4.3 Framework-Controlled Inputs

#### Takeaway
React, Vue, and Angular each maintain their own state and listen to different events. Use native setters plus the framework's expected events, verify state after a tick, and do not assume one generic `dispatchEvent(new Event("input"))` works everywhere.

#### Cited Findings

- React controlled inputs use an internal value tracker and synthetic event system; changing `.value` directly does not trigger React's `onChange`. The native-prototype-setter plus bubbling `input` event approach is the community-standard workaround. [Stack Overflow answer](https://stackoverflow.com/questions/23892547/what-is-the-best-way-to-trigger-change-or-input-event-in-react-js); [React input docs](https://react.dev/reference/react-dom/components/input)
- Vue's `v-model` on text inputs listens to the `input` event; on selects, checkboxes, and radios it listens to `change`. The `.lazy` modifier switches text inputs to `change`; `.number` and `.trim` transform the value. [Vue form input bindings](https://vuejs.org/guide/essentials/forms.html)
- Angular's `DefaultValueAccessor` listens to `input` (and composition events); `SelectControlValueAccessor` and `CheckboxControlValueAccessor` listen to `change`. `ngModel` updates on those events. [Angular forms](https://angular.dev/guide/forms)
- Native DOM events dispatched by script have `isTrusted: false`; frameworks generally accept them, but security-sensitive widgets and some custom controls may ignore untrusted events. [MDN isTrusted](https://developer.mozilla.org/en-US/docs/Web/API/Event/isTrusted)
- `event.composed` controls whether an event crosses shadow boundaries; `bubbles` controls upward propagation; both matter for listeners attached outside a shadow root. [MDN Event](https://developer.mozilla.org/en-US/docs/Web/API/Event)

#### Inferences

- React adapter:
  - Use native prototype setters for `value`, `checked`, and `selected`.
  - Dispatch bubbling `input` for text/textarea; `change` for select/checkbox/radio; consider a `click` only for components that require it.
  - Wait a microtask/animation frame, then re-read the value and check for a reset; React may re-render if state did not update.
  - For React 16+ use the native setter; older React versions may need a simulated `change` event. Detect by testing; do not ship version-specific hacks blindly.
- Vue adapter:
  - Text/textarea: native setter + `input`.
  - Select/checkbox/radio: native setter/checked + `change`.
  - For `.lazy`, dispatch `change`; for `.trim`/`.number`, set the value the app expects and let Vue's handler transform; consider dispatching `compositionend` if IME composition is simulated.
  - Custom Vue components may use `modelValue`/`update:modelValue`; a native input event on the inner input is usually required.
- Angular adapter:
  - Text: native setter + `input`; select/checkbox: `change`.
  - Angular may use `ng-reflect-*` attributes in dev mode; do not depend on them in production.
  - For reactive forms, ensure the control is not disabled; disabled controls are excluded from the form group and may be ignored.
- Generic adapter:
  - Dispatch `input` and `change` with `bubbles: true, composed: true`; for shadow-DOM controls, some frameworks listen on the host or use retargeted events.
  - Dispatch `blur`/`focusout` only when needed to commit; avoid triggering validation mid-fill.
- Verification is mandatory: read back the DOM value and, where possible, observe whether the app's derived UI (summary text, validation state) updated. If a framework resets the value, report a verification failure rather than claiming success.
- For React/Vue/Angular apps with server-side rendering/hydration, wait for hydration to finish before filling; filling during SSR can be overwritten.

#### Gaps

- Framework-specific behavior varies by major version and by custom component libraries; the cited docs cover core behavior, not every UI kit.
- Svelte, Solid, Preact, and other frameworks were not separately verified; test adapters generically.
- No universal way to detect which framework controls a given input; infer from DOM attributes/event listeners (debugger only) and fall back to generic events.

### 4.4 Custom Widgets: Comboboxes, Contenteditable, Dates, Masks, Files, Canvas

#### Takeaway
Custom widgets are stateful components, not simple inputs. Use the WAI-ARIA pattern as a guide for comboboxes, use `execCommand("insertText")` only as a pragmatic contenteditable fallback, and construct files via `DataTransfer`. For canvas or highly custom controls, accept that a trusted-input/debugger path may be required or that the field is unsupported.

#### Cited Findings

- The WAI-ARIA Authoring Practices combobox pattern uses an input with `role="combobox"`, `aria-expanded`, `aria-controls`, and `aria-activedescendant`, with a popup listbox, grid, tree, or dialog; it distinguishes select-only from editable comboboxes and specifies keyboard interaction. [APG combobox](https://www.w3.org/WAI/ARIA/apg/patterns/combobox/)
- `document.execCommand("insertText")` inserts text at the current selection in a contenteditable/input and is deprecated but still supported in Chrome; it can preserve undo behavior that direct DOM mutation loses. [MDN execCommand](https://developer.mozilla.org/en-US/docs/Web/API/Document/execCommand)
- `beforeinput`/`input` with `inputType: "insertText"` are the modern editing events; rich editors may handle them, but behavior is editor-specific. [MDN InputEvent](https://developer.mozilla.org/en-US/docs/Web/API/InputEvent)
- `DataTransfer` has a constructor and `items.add(file)`; `DataTransfer.files` returns a `FileList`; `DataTransfer` is also used for drag-and-drop and clipboard events. [MDN DataTransfer](https://developer.mozilla.org/en-US/docs/Web/API/DataTransfer)
- `HTMLInputElement.files` returns a `FileList`; the property is commonly assigned from a `DataTransfer`'s `files` in Chrome-based tooling, although MDN does not document assignment as a stable cross-browser API. [MDN HTMLInputElement.files](https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement/files)
- Native date/time inputs use normalized value formats (`YYYY-MM-DD`, `HH:mm`, etc.); `showPicker()` requires a user gesture. [MDN HTMLInputElement](https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement); [MDN showPicker](https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement/showPicker)
- The Clipboard API is available in secure contexts and extension pages; clipboard writes may require permission/user activation depending on context. [MDN Clipboard API](https://developer.mozilla.org/en-US/docs/Web/API/Clipboard_API)
- `File` can be constructed in the content script from bytes (`File`/`Blob`); a `File` object cannot be sent through runtime messaging because messaging is JSON-only. [MDN File](https://developer.mozilla.org/en-US/docs/Web/API/File); [Messaging](https://developer.chrome.com/docs/extensions/develop/concepts/messaging)

#### Inferences

- Combobox adapter:
  1. Focus the combobox input; click it or dispatch a user-like open action (for many widgets, a trusted click or `ArrowDown` keydown is needed).
  2. Wait for the popup (`role="listbox"`, `role="grid"`, or a portal with options) using MutationObserver and a timeout.
  3. For editable comboboxes, set the query via native setter/input, wait for filtered options, then click an option or set `aria-activedescendant` and dispatch `ArrowDown`/`Enter`.
  4. For select-only comboboxes, do not type; open and choose the matching option by accessible name/value.
  5. Verify the input's displayed value and `aria-expanded` state; close the popup if it remains open.
  6. Handle options portaled outside the shadow root, virtualized lists, and async loading; never select an option that appears after the timeout without user confirmation.
- Contenteditable / rich editor adapter:
  - Focus the editable element, set the selection/caret, then use `execCommand("insertText", false, text)` as the pragmatic fallback for editors that cannot be driven by property setters.
  - Try `beforeinput` with `inputType: "insertText"` first for editors that support modern events; verify the resulting text.
  - Rich editors (ProseMirror, Slate, Lexical, Quill, Draft.js, CKEditor, TinyMCE) have internal models; direct DOM mutation or pasting HTML may desynchronize them. Prefer their public APIs if exposed and authorized; otherwise use insertText and verify.
  - Do not paste untrusted HTML; if pasting, use plain text/`text/plain` only.
- File upload adapter:
  - Reconstruct a `File` in the content script from a base64 chunk stream sent by the service worker, or fetch the file bytes from an authorized extension URL.
  - Create a `DataTransfer`, call `items.add(file)`, assign `dataTransfer.files` to `input.files` if accepted, and dispatch `change` (bubbles).
  - For drag-and-drop zones, dispatch `dragenter`, `dragover`, and `drop` with a `DataTransfer`; some zones require a trusted event or check `dataTransfer.types` and `dropEffect`.
  - Respect `accept` and `multiple`; never attempt to set a local filesystem path; do not bypass the file picker for any purpose other than the explicitly selected file.
  - Verify the page's file list/thumbnail and any upload state; report whether the input accepted the file.
- Date/masked input adapter:
  - Native date/time/number/color: set the normalized value via native setter + input/change; check `validity`.
  - Masked inputs (Cleave.js, IMask, react-input-mask, text-mask): set the formatted value and dispatch input/change; the mask may reformat on input. If the widget rejects the value, simulate typing character-by-character or use the library's API if exposed.
  - Custom date pickers (Flatpickr, react-datepicker, MUI DatePicker): setting the text input alone may not update internal state. Click the input to open the calendar, navigate months, click the day cell, or use an exposed instance API only when the product explicitly supports it. Verify the formatted value.
- Canvas-based controls:
  - Canvas has no DOM text/value; filling requires coordinate-level mouse/keyboard input or an app-specific API. Treat as unsupported for the default engine; use the debugger fallback only with explicit user consent, and flag it as best-effort.
- Payment fields:
  - Cross-origin payment iframes (Stripe Elements, Adyen, Braintree, PayPal) are provider-controlled; the extension can fill child inputs only if host permissions allow injection, and some providers require their own SDK. Do not store or log card data; defer to provider-hosted fields and PCI obligations.

#### Gaps

- No universal API for custom widgets (comboboxes, date pickers, rich editors); adapters are inherently site/version-specific.
- `input.files` assignment behavior across Chrome versions and frameworks is not fully documented; test on the target Chrome and keep a fallback to the debugger or manual user action.
- Rich text editor compatibility is a research project of its own; prioritize the editors seen in target sites and measure success rates.
- Canvas and shadow-DOM payment fields may be unreachable; scope expectations.

### 4.5 Trusted Events and the Debugger Fallback

#### Takeaway
Synthetic DOM events are untrusted and may be ignored by browser/user-activation-gated controls. The debugger/CDP path produces trusted input but is visible and intrusive. Use it only when the user explicitly opts in for a page after untrusted filling fails.

#### Cited Findings

- `Event.isTrusted` is `true` only for events generated by the user agent; events created with `dispatchEvent()` have `isTrusted: false`. [MDN isTrusted](https://developer.mozilla.org/en-US/docs/Web/API/Event/isTrusted)
- `HTMLInputElement.showPicker()` requires transient user activation; script-triggered `.click()` on a file input or `showPicker()` may be blocked without a user gesture. [MDN showPicker](https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement/showPicker)
- Chrome's debugger API can send CDP input events (`Input.dispatchKeyEvent`, `Input.dispatchMouseEvent`) and has a visible infobar that the user closes by clicking Cancel (which ends the session). [chrome.debugger](https://developer.chrome.com/docs/extensions/reference/api/debugger)
- A Chromium extensions thread treats debugger-based automation as an accepted use case, while noting the warning bar and user experience. [Chromium extensions discussion](https://groups.google.com/a/chromium.org/g/chromium-extensions/c/rAnE8u8ylZ4)

#### Inferences

- Default path should never require trusted events: native setters + input/change + verification works for most standard forms and many frameworks. Track per-site compatibility and only escalate when verification fails.
- Escalation flow:
  1. User clicks "Fill" in the side panel.
  2. Content script fills with native setters/events and verifies.
  3. If verification fails on required fields, show a clear message: "This site requires simulated keyboard input. Enable compatibility mode?" with an explanation of the debugger warning bar.
  4. On explicit consent, attach the debugger to that tab, focus the field, dispatch trusted key/mouse events via CDP, verify, and detach in a `finally` block.
  5. Never attach silently, never keep the session open after the fill, and surface any detach failure.
- Trusted input does not solve application-level validation: a framework can still reject a value or reset it. Always verify and never claim success without reading the resulting state.
- For file inputs, try `DataTransfer` first; `showPicker()` requires user activation and should only be invoked from a real click path (for example, a button click in the side panel may not grant activation to the content script's page; test).
- Do not attempt to bypass CAPTCHA, anti-bot challenges, or payment authentication with trusted input; those are explicit stop conditions for the human-in-the-loop.

#### Gaps

- Whether a given framework accepts untrusted events varies; there is no reliable preflight check. Build a failure report and use it to tune adapters.
- Debugger behavior on enterprise-managed browsers and restricted pages is not verified; handle attach errors.
- The side panel's user gesture may not propagate as user activation to a content script; test permission/gesture boundaries rather than assuming.

### 4.6 Verification, Idempotency, and Failure Modes

#### Takeaway
A fill is not complete when an event is dispatched; it is complete when the page's own controls reflect the intended values and validation state. Treat every fill as a transaction with verification, explicit failure reasons, and no automatic submit.

#### Cited Findings

- `HTMLInputElement.validity`/`checkValidity()`/`reportValidity()` expose constraint validation state; `setCustomValidity()` lets a page mark invalid. [MDN Constraint validation](https://developer.mozilla.org/en-US/docs/Web/HTML/Constraint_validation)
- `MutationObserver` can observe whether the page replaced or re-rendered a field after filling; it batches records asynchronously and does not cross shadow/iframe boundaries. [MDN MutationObserver](https://developer.mozilla.org/en-US/docs/Web/API/MutationObserver)
- React and other frameworks may reset controlled values if their state did not update; the native-setter workaround is intended to update state, but verification is still required. [Stack Overflow answer](https://stackoverflow.com/questions/23892547/what-is-the-best-way-to-trigger-change-or-input-event-in-react-js)
- Form submission is a separate page action; the extension should not dispatch `submit`, click submit buttons, or bypass validation. [HTML form submission](https://developer.mozilla.org/en-US/docs/Web/HTML/Element/form)

#### Inferences

- Verification steps:
  1. Re-read the control's value/checked state after a tick.
  2. Check `validity.valid` (and `validationMessage`) where appropriate; do not force invalid data.
  3. Observe whether the app re-rendered/reset the field within a short window; if so, mark as failed and stop retrying until the user intervenes.
  4. For custom widgets, check the visible selected label and aria state, not just hidden input values.
  5. Present a per-field result in the side panel: filled, skipped (not visible/excluded), failed (verification/framework), needs-user.
- Idempotency:
  - Keep a per-document fill ledger keyed by stable field identity (frame + element path + label/name + occurrence index). Do not refill fields the user edited after a fill.
  - On SPA re-render, re-associate by semantic identity where possible; if the DOM node changed but the field label/name matches, offer to apply the same value rather than silently overwriting.
  - Clear the ledger on full navigation; persist only non-sensitive job state in `storage.session`.
- Failure taxonomy:
  - `not_found` (no candidate), `not_visible`, `disabled`, `readonly`, `unsupported_widget`, `untrusted_event_ignored`, `framework_reset`, `validation_failed`, `csp_or_access_blocked`, `cross_origin_frame`, `trusted_input_required`, `user_cancelled`, `timeout`.
- Logging/telemetry:
  - Prefer local counters and user-visible diagnostics; if telemetry is collected, disclose it, avoid field values/PII, and follow CWS Limited Use and the privacy note in this folder.
  - Provide a copyable diagnostic report with field labels and error codes, not values.
- UX:
  - Never auto-submit. Show a clear "Review before submitting" state.
  - Let the user edit proposed values before filling and undo/clear after filling.
  - Make side-panel controls keyboard accessible and announce completion via ARIA live regions inside the extension page.
  - Avoid scrolling the page aggressively while filling; batch focus changes and respect reduced motion.

#### Gaps

- No standard way to measure framework state other than observable DOM/UI; some apps keep state entirely in memory until submit, so verification is best-effort.
- Anti-bot systems may treat rapid programmatic fills as suspicious; pacing and human-in-the-loop are product decisions, not platform guarantees.

---

## 5. Security, Privacy, and Policy Boundaries

### Takeaway
The page is hostile, content scripts are semi-trusted, and the service worker/extension pages are the trusted core. The extension must minimize permissions and data movement, avoid putting PII in page DOM, validate all messages, bundle all logic, and treat broad host permissions and debugger access as high-review-risk features.

### Cited Findings

- Chrome security guidance: keep `web_accessible_resources` and `externally_connectable` minimal; use HTTPS; validate message senders; content scripts are not trusted and can be manipulated by the page or compromised via the renderer; do sensitive operations in the service worker; do not send secrets or cross-origin data to content scripts. [Stay secure](https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure)
- Avoid `innerHTML`/`document.write()`; build nodes and use `textContent`. Page Trusted Types and CSP can affect DOM sink behavior. [Stay secure](https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure)
- Content scripts can be affected by page DOM clobbering/named items and side-channel attacks; content-script messages should be treated as attacker-influenced. [Stay secure](https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure); [OWASP Browser Extension Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Browser_Extension_Vulnerabilities_Cheat_Sheet.html)
- Chrome Web Store program policies require a single narrow purpose, the narrowest permissions, no future-proofing, disclosure of user-data handling (including local-only processing), Limited Use, and no remote code in MV3. [CWS program policies](https://developer.chrome.com/docs/webstore/program-policies/); [Use of Permissions](https://developer.chrome.com/docs/webstore/program-policies/permissions); [User Data FAQ](https://developer.chrome.com/docs/webstore/program-policies/user-data-faq); [MV3 requirements](https://developer.chrome.com/docs/webstore/program-policies/mv3-requirements)
- The User Data FAQ defines user data to include form data, PII, financial/payment data, authentication information, website content, and browsing activity; a privacy policy is required even if data is processed/stored only locally; prominent disclosure and dashboard disclosures are enforced. [User Data FAQ](https://developer.chrome.com/docs/webstore/program-policies/user-data-faq)
- Remote code is prohibited; remote config/feature flags are allowed only if no logic is fetched. The documented exceptions are the Debugger and User Scripts APIs, still subject to policy. [MV3 requirements](https://developer.chrome.com/docs/webstore/program-policies/mv3-requirements); [Remote hosted code](https://developer.chrome.com/docs/extensions/develop/migrate/remote-hosted-code)
- Broad host permissions (`<all_urls>`, `*://*/*`, `https://*/*`) display "Read and change all your data on all websites"; sensitive/pervasive permissions and broad access increase CWS review scrutiny. [Permissions list](https://developer.chrome.com/docs/extensions/reference/permissions-list); [CWS review process](https://developer.chrome.com/docs/webstore/review-process)
- Trusted Types enforcement is implemented per document/realm; the W3C Trusted Types wiki notes that isolated worlds may be unaffected, while a Mozilla bug report says Trusted Types can prevent content scripts from running in both ISOLATED and MAIN worlds, with a proposed patch to exempt isolated scripts. Chrome's exact behavior is not confirmed here. [Trusted Types integrations wiki](https://github.com/w3c/webappsec-trusted-types/wiki/Integrations); [Mozilla bug 1947732](https://bugzilla.mozilla.org/show_bug.cgi?id=1947732)
- OWASP notes that extension storage is not encrypted by default, shadow DOM does not protect PII from page scripts if rendered in the page, and main-world execution with sensitive data is dangerous. [OWASP Browser Extension Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Browser_Extension_Vulnerabilities_Cheat_Sheet.html)

### Inferences

- Threat model:
  - malicious or compromised web page;
  - compromised renderer/content script;
  - malicious or compromised extension dependency;
  - attacker with local machine access;
  - compromised developer account/publishing pipeline;
  - malicious web page attempting to message the extension via `externally_connectable`;
  - network attacker (use HTTPS only);
  - another extension reading page DOM or WAR resources.
- Data minimization:
  - Only send the field values needed for the current fill from the service worker to the content script, one field or one small batch at a time, and clear them after use.
  - Keep full profile, résumé files, EEO/demographic answers, and secrets in the companion app or extension-side storage the content script never sees.
  - Do not render the full profile or sensitive answers in a page overlay; use the side panel.
  - Form values inevitably become visible to the page's own scripts once filled; disclose this and fill only after explicit user action.
- Permission model:
  - Default: `activeTab` + `scripting` + `storage` + `sidePanel` (+ minimal optional permissions).
  - Request optional host permissions at runtime on a user gesture for a specific origin; explain why.
  - Avoid `<all_urls>` unless a documented multi-origin ATS flow requires it; prepare a review justification and user-facing disclosure.
  - Treat `debugger`, `tabs` (if needed), `webNavigation`, `history`, `cookies`, `webRequest`, and broad host permissions as high-scrutiny.
- Message security:
  - Validate `sender.id`, `sender.url`/`sender.origin`, `sender.tab.id`, `sender.frameId`, and `sender.documentId`.
  - Allow-list message actions; validate payload types/ranges/lengths; reject unknown fields; rate-limit.
  - Do not expose privileged operations through `onMessageExternal`; if external messaging is required, authenticate/allow-list origins and restrict to non-sensitive actions.
  - Never pass secrets, auth tokens, or full profile objects to content scripts.
- DOM security:
  - Avoid `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, `eval`, and `new Function`.
  - Use `textContent`/`createElement`; sanitize any HTML if absolutely necessary (prefer not to).
  - Avoid Trusted Types sinks; if a site enforces Trusted Types, test whether isolated-world DOM writes are affected and provide a safe fallback.
  - Page can clobber global names/properties; access native prototypes/functions carefully, cache references from the isolated world, and avoid relying on `window` properties that page scripts can overwrite.
- UI security:
  - Side panel is trusted extension UI, not reachable by page scripts.
  - Closed shadow DOM overlay is a usability isolation, not a secret vault; page can remove/overlay host and other extensions can inspect closed roots via `chrome.dom`.
  - Validate overlay click targets; handle page overlays and z-index wars; allow user to disable overlay.
- Storage/companion:
  - Extension storage is not encrypted; do not store secrets/durable PII there.
  - Use companion app OS keychain + encrypted database (e.g., SQLCipher/OS keystore) for durable PII; native messaging only, exact `allowed_origins`.
  - Keep native host minimal and validate all messages; do not expose a localhost HTTP server unless necessary; if used, bind loopback and authenticate.
- Supply chain and publishing:
  - Lock dependencies, audit, minimize dependencies, use 2FA/security keys, least-privilege publisher access.
  - No obfuscation (CWS disallows); minification may slow review.
  - Have a remote kill switch using data-only config (disable a site adapter/feature) that does not fetch code.
- Incident response:
  - Ability to revoke companion tokens, disable site adapters via config, publish a fixed extension, and notify users per policy.
  - Clear local session data on logout; do not leave PII in `storage.local`.

### Gaps

- Chrome's exact Trusted Types behavior for isolated-world content scripts is unresolved in the fetched sources; test against a TT-enforcing site and Chrome versions.
- CWS review treatment of `debugger` and `userScripts` in an autofill context is not published as a bright-line rule.
- Cross-origin payment/PCI obligations are compliance-specific; engage counsel/compliance before handling card data.
- The privacy/security note in this folder covers legal/compliance detail in more depth; this section is architecture-focused.

---

## 6. Cross-Browser Behavior

### Takeaway
Chrome is the reference platform, Edge follows Chromium with its own MV2 timeline, Brave is Chromium with limited MV2 retention, and Arc lacks side-panel API support per community reports. Firefox and Safari have different extension models and should be treated as separate ports, not drop-in targets.

### Cited Findings

- **Chrome:** MV3 only; MV2 disabled everywhere Chrome 138 (July 24, 2025) and removed from CWS August 31, 2026; side panel 114+, `userScripts` 120+, offscreen 109+, `chrome.dom` 88+, debugger and activeTab available. [MV2 timeline](https://developer.chrome.com/docs/extensions/develop/migrate/mv2-deprecation-timeline); [sidePanel](https://developer.chrome.com/docs/extensions/reference/api/sidePanel); [userScripts](https://developer.chrome.com/docs/extensions/reference/api/userScripts); [offscreen](https://developer.chrome.com/docs/extensions/reference/api/offscreen); [dom](https://developer.chrome.com/docs/extensions/reference/api/dom)
- **Microsoft Edge:** Chromium-based; Partner Center stopped accepting new MV2 extensions in July 2022; MV2 deprecation warnings begin August 2026 and user warnings mid-September 2026; users can no longer re-enable MV2 in November 2026; consumer support is targeted to end by end of 2026; enterprise deprecation expected early 2027. [Microsoft Edge MV3 timeline](https://learn.microsoft.com/en-us/microsoft-edge/extensions/developer-guide/manifest-v3); [Edge MV3 blog](https://blogs.windows.com/msedgedev/2026/08/07/moving-the-microsoft-edge-extensions-ecosystem-forward-with-manifest-version-3/)
- **Brave:** Chromium-based; Brave announced limited continued MV2 support for AdGuard, uBlock Origin, uMatrix, and NoScript via `brave://settings/extensions/v2`, while other MV2 extensions are disabled when removed from the Chrome Web Store. [Brave MV2 blog](https://brave.com/blog/brave-shields-manifest-v3/)
- **Arc:** Chromium-based, but community comparison reports Arc does not support Chrome's Side Panel API; Chrome has supported side panels since 114, Dia since 1.10.1 (December 2025). [Rio browser side-panel comparison](https://riobrowser.app/features/side-panel)
- **Firefox:** MV3 is supported but uses event pages/background scripts rather than a Chrome-style service worker, a `browser` promise-based namespace, different UI APIs (`sidebar_action` rather than Chrome's side panel), and retains MV2 support; it is not a drop-in Chrome port. [MDN Firefox MV3 migration guide](https://extensionworkshop.com/documentation/develop/manifest-v3-migration-guide/)
- **Safari:** Safari Web Extensions use a different packaging/review pipeline (Xcode/App Store) and different API/UI support; not a drop-in Chrome extension target. [Apple Safari Web Extensions](https://developer.apple.com/documentation/safariservices/safari_web_extensions)

### Inferences

- Ship Chrome/Edge first; feature-detect `chrome.sidePanel` and provide a fallback UI (extension tab or popup) for browsers without it.
- For Brave, test side-panel and extension API behavior on the target Brave version; Brave Shields may affect page scripts/injected UI, and its MV2 policy is narrower than Chrome's but not relevant to an MV3-only product.
- For Arc, assume no side panel; design a fallback overlay or a detached extension window/tab. Do not depend on Chrome-specific side-panel behavior.
- For Firefox, if in scope, build a separate adapter: `browser.*` APIs, event-page lifecycle, no service worker, different `sidebar_action`, different `userScripts`/permissions behavior, and a stricter review of host permissions. The field-detection/fill logic can be shared, but the runtime shell cannot.
- For Safari, treat as a separate product/port with its own packaging and API compatibility testing.
- Test on Chromium variants (Opera, Vivaldi, Chromium) before claiming support; side-panel and API availability may differ.

### Gaps

- Edge and Brave side-panel API support was not independently verified; feature detection and testing are required.
- Firefox/Safari API surface and version support in 2026 were not tested in this research; verify against current MDN/Apple docs.
- Mobile browser extension support is out of scope.

---

## 7. Implications for the Low-Level Design

### Takeaway
Design the extension as a small trusted core plus a page-adapter layer, with explicit capability detection and a human confirmation flow. Prefer side panel + isolated content script + closed-shadow overlay; keep debugger as an opt-in compatibility mode; keep durable PII in the companion app.

### Recommended Components

- **Service worker (trusted core):**
  - Loads context from companion app via native messaging; caches only non-sensitive metadata.
  - Owns job state (`storage.session`), permissions, alarms, sender validation, and message routing.
  - Resolves active tab/frame inventory; routes fill commands to exact `frameId`/`documentId`.
  - Implements rate limits, audit/diagnostic counters, and a kill switch for site adapters.
- **Content script (isolated world, per frame):**
  - Scans DOM recursively (light DOM, open/closed shadow roots, same-origin iframes via child injection, slots).
  - Classifies field candidates with confidence and sensitivity.
  - Runs adapter-specific fill logic; verifies results; reports errors.
  - Renders inline affordance inside a closed shadow root; never renders full PII.
  - Observes SPA navigation and mutations with debounced, bounded observers.
- **Side panel (trusted UI):**
  - Displays detected form steps, proposed mappings, confidence, warnings, and per-field results.
  - Requests optional host permissions on user gesture; explains broad access.
  - Hosts consent, privacy disclosure, and "compatibility input" opt-in.
  - Provides undo/clear and "review before submitting" affordance.
- **Options/onboarding page:**
  - Privacy policy, data-handling disclosures, companion pairing, permission education.
- **Offscreen document:**
  - Clipboard read/write and DOM parsing only; lifecycle managed; no PII persistence.
- **Optional MAIN-world bridge:**
  - Only for a specific site API; no PII; nonce-validated messages; disabled by default.

### Fill Pipeline

1. **Detect:** On user action (or a bounded passive scan), build a frame inventory and scan each frame for form candidates.
2. **Classify:** Apply autocomplete tokens, labels/ARIA, name/id/placeholder, context, and negative signals; compute confidence and sensitivity.
3. **Map:** Map candidates to the context store; handle repeated sections, billing/shipping, and multi-step duplicates; mark ambiguous fields for user choice.
4. **Confirm:** Show the proposed mapping in the side panel; require explicit "Fill selected fields"; warn on sensitive fields; never auto-submit.
5. **Fill:** Send minimal values to the exact frame; run adapter (native, React, Vue, Angular, custom, file, contenteditable); dispatch appropriate events; verify after a tick.
6. **Report:** Show per-field status (filled/skipped/failed/needs-user) and reasons; offer retry via a different adapter or explicit debugger compatibility mode.
7. **Persist only what is needed:** Keep job state in `storage.session`; clear values after fill; store per-site preferences only with consent.

### Adapter Strategy

- Shared interface: `detect(root)`, `classify(element)`, `fill(element, value, options)`, `verify(element, expected)`, `describeFailure()`.
- Adapter families:
  - Native input/textarea/select/checkbox/radio.
  - React/Vue/Angular controlled components (generic event adapters).
  - Web components/form-associated custom elements.
  - ARIA combobox/listbox/grid/tree.
  - Contenteditable/rich text (insertText plus editor-specific).
  - Date/time/masked inputs.
  - File upload/drop zones.
  - Cross-origin iframes (via per-frame injection; provider-specific for payments).
  - Canvas (unsupported by default; explicit best-effort only).
- Capability detection:
  - Check element type, framework markers (with caution), ARIA roles, shadow root, `contenteditable`, `type`, `accept`, and event listeners only when necessary (debugger).
  - Prefer observable behavior/verification over brittle framework detection.
- Fallback ladder:
  1. Native setter + input/change.
  2. Add blur/change/beforeinput/composition events.
  3. Use widget-specific interaction (click option, insertText, calendar cell).
  4. Ask the user to fill manually.
  5. With explicit opt-in, use debugger trusted input.
- Maintain a site-adapter registry with versioned rules; allow remote config to enable/disable adapters (data-only, no code).

### Permission Strategy

- Start with `activeTab`, `scripting`, `storage`, `sidePanel`, `alarms` (and minimal optional permissions).
- Request optional host permissions per origin on a user gesture; explain the specific site and why access is needed.
- Use `<all_urls>` only if a documented multi-origin flow cannot work otherwise; prepare a CWS justification, onboarding explanation, and least-privilege review.
- Avoid `tabs`, `webNavigation`, `history`, `cookies`, `webRequest`, and `debugger` unless a concrete feature requires them; each adds warning/review cost.
- Implement graceful denial: if permission is denied, keep manual fill/copy-paste paths available.

### UI Strategy

- Side panel is the primary review/confirm surface.
- Closed-shadow inline affordance is optional and minimal; no PII in the page.
- Popup only for quick status/links; do not put multi-step confirmation there.
- Avoid page iframes; if an iframe is unavoidable, use an extension-packaged outer iframe and test page CSP.
- Ensure keyboard access, focus management, ARIA live status, and reduced-motion support inside extension pages.

### Security Strategy

- No remote code; bundle adapters and mapping logic; remote config only for data/feature flags.
- Strict extension-page CSP; no `eval`, no inline script, no remote scripts.
- Avoid `innerHTML`; use safe DOM construction; test Trusted Types compatibility.
- Validate all message senders and payloads; never send secrets/full profile to content scripts.
- Keep debugger opt-in and short-lived; show the warning bar; never hide it.
- Keep durable PII in the companion app encrypted store; extension storage only for ephemeral/non-sensitive state.
- Follow CWS privacy disclosure/dashboard requirements from the first release; form data is user data.

### Reliability and Testing

- Unit-test adapters with fixture DOM for React/Vue/Angular, shadow DOM, combobox, contenteditable, file upload, and date/mask controls.
- Integration-test on representative ATS/admissions forms; record success/failure by field type and adapter.
- Test:
  - SPA route changes and bfcache restores;
  - cross-origin iframes and `about:blank`/`srcdoc` frames;
  - open/closed shadow roots;
  - CSP and Trusted Types-enforcing pages;
  - forms with hidden/honeypot/disabled/readonly fields;
  - file inputs and drag-drop zones;
  - multi-step/repeated sections;
  - worker termination and message retry;
  - permission denial and optional permission grant;
  - browser variants (Chrome, Edge, Brave, Arc; Firefox/Safari if in scope).
- Add diagnostics that record field labels/roles and error codes, never values; let users export a redacted report.
- Measure fill latency and worker CPU; bound scans and observers.

### Open Design Decisions

- Side panel only vs. side panel + inline overlay vs. fallback tab for Arc/non-supporting browsers.
- Whether to support `<all_urls>` for multi-page ATS flows or rely on per-origin optional permissions.
- Whether debugger compatibility mode ships in v1 or is deferred until adapter failure data justifies it.
- Whether `userScripts` is in scope at all (probably not for v1).
- Whether to support Firefox/Safari in the first year; if yes, separate runtime shells.
- How much remote data-only config is acceptable under CWS policy (adapters list? feature flags? thresholds?) without looking like remote logic.
- How to handle cross-origin payment fields and PCI scope; likely defer to provider-hosted fields/manual entry.

### Gaps

- No production data yet on which frameworks/widgets dominate the target sites; adapter priorities should be driven by measurement.
- The exact permission set and review outcome for the chosen host-permission strategy are unknown until a CWS submission is tested.
- Firefox/Safari portability cost is not estimated.

---

## 8. Confidence and Open Questions

### High Confidence

- MV3 service-worker lifecycle, idle timeout, request/fetch limits, and alarm minimum (30 seconds).
- Isolated vs MAIN world behavior and the basic content-script API surface.
- `chrome.storage` quotas and `storage.session` clearing/exposure defaults.
- Offscreen document constraints and side-panel lifecycle/API basics.
- `activeTab` vs host permission warning behavior and the `<all_urls>` warning text.
- Chrome and Edge MV2 deprecation timelines; Brave's limited MV2 retention.
- React native-setter workaround and the general input/change event model.
- WAI-ARIA combobox pattern and the lack of a standard semantic field-classification API.
- DataTransfer/file construction basics and the JSON-only messaging limitation.
- Debugger warning bar, single-client-per-tab constraint, and CDP input availability.
- Extension-page CSP and remote-code prohibition.

### Medium Confidence

- Exact behavior of content-script-injected extension iframes under page `frame-src` (community reports + W3C issue conflict; recommend extension-packaged outer frame).
- Chrome Trusted Types behavior for isolated-world content scripts (W3C wiki vs Mozilla bug).
- Whether `input.files = dataTransfer.files` is uniformly supported across Chrome versions/frameworks (widely used, not clearly documented as a stable cross-browser API).
- Edge and Brave `sidePanel` API support (feature-detect and test).
- Vue/Angular exact event sequences in current versions and common UI libraries (core docs verified, component libraries not).
- Acorn/Arc side-panel limitation (community comparison, not official Arc docs).
- `webNavigation` + bfcache behavior in all current Chrome versions.

### Low Confidence / Unverified

- Rich text editor (ProseMirror, Slate, Lexical, Quill, Draft.js, etc.) compatibility and the safest insertion path.
- Canvas-based form filling; likely best-effort/CDP-only.
- Masked-input and custom date-picker libraries' state updates when set programmatically.
- CWS review outcomes for `debugger`/`userScripts` in an autofill product.
- Firefox/Safari API support details and portability effort.
- Enterprise policy interactions with debugger/permissions.
- Exact anti-bot/honeypot responses on target sites.

### Research Gaps to Close Before LLD Freeze

- Test a failing-then-escalating fill on real target ATS/admissions sites to quantify how often synthetic events are rejected.
- Build a small prototype for React/Vue/Angular + one custom combobox + one date picker + one file upload and measure verification success.
- Confirm CWS guidance on `debugger` compatibility mode and host-permission strategy.
- Confirm Trusted Types behavior on a test page in current Chrome.
- Confirm Edge/Brave/Arc side-panel behavior on current builds.
- Decide Firefox/Safari scope explicitly.

---

## 9. Source List

**Chrome extension platform**
- https://developer.chrome.com/docs/extensions/develop/concepts/service-workers/lifecycle
- https://developer.chrome.com/docs/extensions/develop/concepts/content-scripts
- https://developer.chrome.com/docs/extensions/develop/concepts/messaging
- https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging
- https://developer.chrome.com/docs/extensions/develop/concepts/declare-permissions
- https://developer.chrome.com/docs/extensions/develop/concepts/activeTab
- https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure
- https://developer.chrome.com/docs/extensions/develop/migrate/mv2-deprecation-timeline
- https://developer.chrome.com/docs/extensions/develop/migrate/remote-hosted-code
- https://developer.chrome.com/docs/extensions/reference/api/runtime
- https://developer.chrome.com/docs/extensions/reference/api/storage
- https://developer.chrome.com/docs/extensions/reference/api/offscreen
- https://developer.chrome.com/docs/extensions/reference/api/sidePanel
- https://developer.chrome.com/docs/extensions/reference/api/alarms
- https://developer.chrome.com/docs/extensions/reference/api/webNavigation
- https://developer.chrome.com/docs/extensions/reference/api/scripting
- https://developer.chrome.com/docs/extensions/reference/api/dom
- https://developer.chrome.com/docs/extensions/reference/api/debugger
- https://developer.chrome.com/docs/extensions/reference/api/userScripts
- https://developer.chrome.com/docs/extensions/reference/api/action
- https://developer.chrome.com/docs/extensions/reference/api/permissions
- https://developer.chrome.com/docs/extensions/reference/permissions-list
- https://developer.chrome.com/docs/extensions/reference/manifest/web-accessible-resources
- https://developer.chrome.com/docs/extensions/develop/ui/options-page
- https://developer.chrome.com/blog/chrome-120-beta-whats-new-for-extensions
- https://developer.chrome.com/docs/extensions/whats-new
- https://developer.chrome.com/docs/extensions/reference/api/

**Chrome Web Store policy**
- https://developer.chrome.com/docs/webstore/program-policies/
- https://developer.chrome.com/docs/webstore/program-policies/permissions
- https://developer.chrome.com/docs/webstore/program-policies/user-data-faq
- https://developer.chrome.com/docs/webstore/program-policies/mv3-requirements
- https://developer.chrome.com/docs/webstore/program-policies/quality-guidelines
- https://developer.chrome.com/docs/webstore/review-process

**Web platform / DOM / frameworks**
- https://developer.mozilla.org/en-US/docs/Web/API/Navigation_API
- https://developer.mozilla.org/en-US/docs/Web/API/Window/pageshow_event
- https://developer.mozilla.org/en-US/docs/Web/API/MutationObserver
- https://developer.mozilla.org/en-US/docs/Web/API/Element/attachShadow
- https://developer.mozilla.org/en-US/docs/Web/API/Event
- https://developer.mozilla.org/en-US/docs/Web/API/Event/composedPath
- https://developer.mozilla.org/en-US/docs/Web/API/Event/isTrusted
- https://developer.mozilla.org/en-US/docs/Web/API/Element/checkVisibility
- https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement
- https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement/showPicker
- https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement/files
- https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement/labels
- https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement/validity
- https://developer.mozilla.org/en-US/docs/Web/HTML/Constraint_validation
- https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Attributes/autocomplete
- https://developer.mozilla.org/en-US/docs/Web/API/DataTransfer
- https://developer.mozilla.org/en-US/docs/Web/API/File
- https://developer.mozilla.org/en-US/docs/Web/API/Document/execCommand
- https://developer.mozilla.org/en-US/docs/Web/API/InputEvent
- https://developer.mozilla.org/en-US/docs/Web/API/HTMLElement/change_event
- https://developer.mozilla.org/en-US/docs/Web/API/Clipboard_API
- https://www.w3.org/WAI/ARIA/apg/patterns/combobox/
- https://react.dev/reference/react-dom/components/input
- https://vuejs.org/guide/essentials/forms.html
- https://angular.dev/guide/forms
- https://developer.mozilla.org/en-US/docs/Web/API/ElementInternals
- https://stackoverflow.com/questions/23892547/what-is-the-best-way-to-trigger-change-or-input-event-in-react-js
- https://stackoverflow.com/questions/24641592/injecting-iframe-into-page-with-restrictive-content-security-policy
- https://about.crunchbase.com/blog/create-chrome-extension-sidebar
- https://github.com/w3c/webextensions/issues/982
- https://crxjs.dev/concepts/content/
- https://docs.stripe.com/payments/elements
- https://github.com/w3c/webappsec-trusted-types/wiki/Integrations
- https://bugzilla.mozilla.org/show_bug.cgi?id=1947732
- https://cheatsheetseries.owasp.org/cheatsheets/Browser_Extension_Vulnerabilities_Cheat_Sheet.html

**Other browsers and policy**
- https://learn.microsoft.com/en-us/microsoft-edge/extensions/developer-guide/manifest-v3
- https://blogs.windows.com/msedgedev/2026/08/07/moving-the-microsoft-edge-extensions-ecosystem-forward-with-manifest-version-3/
- https://brave.com/blog/brave-shields-manifest-v3/
- https://riobrowser.app/features/side-panel
- https://extensionworkshop.com/documentation/develop/manifest-v3-migration-guide/
- https://developer.apple.com/documentation/safariservices/safari_web_extensions
- https://www.electronjs.org/docs/latest/api/safe-storage
- https://www.zetetic.net/sqlcipher/
- https://owasp.org/www-project-application-security-verification-standard/
- https://groups.google.com/a/chromium.org/g/chromium-extensions/c/rAnE8u8ylZ4
