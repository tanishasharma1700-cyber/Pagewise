# PageWise – Production Audit
## Architecture
Static site: `index.html` (entry point), `app.js` (UI, storage, workflow), `core.js` (pure logic, unit-tested), `style.css`, `service-worker.js`, `manifest.json`, icons. Libraries from CDN: Tesseract.js 5.1.1, PDF.js 3.11.174 (exact versions). Projects: IndexedDB `pagewise`; preferences: localStorage `pw_*`; caches `pagewise-shell-<version>` and `pagewise-libs`.
## Data flow and network (reviewed in code)
Files are read with the File API, rendered/decoded in the page, OCR'd by Tesseract.js in a Web Worker, and stored in IndexedDB. Network requests: own host; cdn.jsdelivr.net (Tesseract.js, its worker/core); cdnjs.cloudflare.com (PDF.js); the English data also comes from cdn.jsdelivr.net (@tesseract.js-data/eng, per Tesseract.js docs – not captured on a real network). No user content is sent anywhere by the app's code; this is a code review, not a packet capture. No API keys, accounts, analytics or ads.
## Findings and status
| Area | Finding | Status |
|---|---|---|
| Rendering | All user/OCR/imported text escaped or set via properties; SVG ids/coordinates numeric-only after `PW.clean` | Fixed, tested |
| Import | JSON validated, typed, size/count capped; thumbnails must be JPEG data URIs; 60 MB file cap; image 30 MB, PDF 150 MB caps | Fixed, tested |
| Storage | Commit-based transactions, unavailable-storage message, duplicate names suffixed, damaged records fail safely, drafts autosaved | Fixed, tested |
| Service worker | Separate shell/library caches, migration, revalidating fetches, only 200 responses cached, own caches only | Fixed, tested (unit + browser) |
| Delete All | Removes only PageWise data | Fixed, tested |
| Mobile | Zoom-out from wide dropdown; toasts covering controls | Fixed, tested |
| OCR | Shared worker, downscale to 2400 px, EXIF orientation, cancel, retry | Implemented; Tesseract.js path unverified |
| Offline setup | Explicit first-visit download, functional self-test, size verification, retry with purge of bad files, storage check; worker-loaded (no-cors) scripts now cacheable | Implemented, tested with mock CDN; real CDN file names/sizes assumed |
| Dependencies | Exact versions pinned, **no Subresource Integrity** (hashes need internet; worker/core/lang data fetched internally by the library cannot carry SRI), **no CSP** (GitHub Pages sets no headers) | **Open risk** |
| Performance | Controlled page-by-page PDF processing, 40-page prompt, canvases released | Unmeasured on low-end phones |
| Content integrity | Notes reuse source sentences (verified by test); questions and people/place lists labelled auto-generated / pattern-matched; heuristics are not AI and are never described as such | Tested |
## Known weaknesses
Rule-based extraction errors (e.g. person names), handwriting and complex layouts poorly read, English OCR only, accessibility not independently audited.

## Android / low-memory review (this round)
Hypothesised causes of the reported failures (unconfirmed): full-resolution decoding in previews and processing, multiple large images alive at once, a new OCR engine per image, the OS discarding the page while the camera app is open (the selected file is then never delivered), and hidden `display:none` inputs. Mitigations are listed in `CHANGELOG.md` and tested in emulation only. Residual risks: very large photos still require one transient decode (mitigated by resize-on-decode where supported); the OCR engine itself (WASM + language data) uses roughly 100 MB or more; the page can still be killed by Android – work is saved after every page but files not yet processed are not persisted.
