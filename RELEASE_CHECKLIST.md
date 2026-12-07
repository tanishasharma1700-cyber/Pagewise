# Release Checklist – decision: **NO-GO** until the physical-Android items A1–A12 pass (the reported Android failures are not verified as fixed)
Automated, executed: ☑ unit ☑ browser ☑ real-document integration ☑ offline setup with network shut down ☑ export/import round trip ☑ hostile-import ☑ delete/rename/duplicate/autosave/refresh recovery ☑ 360/390/412 px layout ☑ no JS errors in test runs.
## Manual items (cannot be done in the build environment)
- **M1 Real CDN setup:** on the live site, online, wait for **Offline ready ✓**. If ⬜ appears, record which item (file name/size assumption wrong).
- **M2 Airplane mode:** close the browser, enable airplane mode, reopen → photo → Create Notes → notes appear; also a digital PDF and a scanned PDF.
- **M3 Real Android Chrome:** gallery picker, camera capture, install to home screen, exports reach Downloads, flowchart finger drag, back button, no sideways scroll at 360 px.
- **M4 Real documents:** printed page photo (good and dim/blurry), screenshot, handwritten page (expect poor), password-protected PDF (message), rotated-page PDF, 60+ page PDF (prompt).
- **M5 Live GitHub Pages:** open `https://USERNAME.github.io/pagewise/`; DevTools console/network clean; no 404; install works.
- **M6 Privacy capture:** DevTools Network while processing a photo: only GET requests to cdn.jsdelivr.net / cdnjs.cloudflare.com; no uploads.
- **M7 Update:** deploy a small change, open twice → new version, projects intact, still offline ready.
- **M8 Low storage:** on a nearly full phone, setup shows the storage message, not "Offline ready".
- **M9 Firefox mobile / desktop Safari smoke test.**
- **M10 Optional hardening:** add SRI hashes to the two `<script>` tags (see DEPLOYMENT_GUIDE §5-G); consider a Content-Security-Policy `<meta>` only after M1–M2 pass.
## Security status
Done: escaping of all rendered text, import validation and caps, file type/size limits, own-cache-only service worker, scoped Delete All. Open: no SRI (CDN scripts), no CSP, unencrypted local storage and exports.

## Physical Android acceptance (mandatory; use a 4 GB phone, Chrome, deployed HTTPS site)
Record phone model, Android and Chrome versions, and pass/fail with a screenshot for each.
- **A1 Gallery, single photo** (JPG from the Photos app) → preview appears → Create Notes → notes shown.
- **A2 Gallery, 5 photos at once** → all 5 listed → processed one by one, progress visible, no crash.
- **A3 Take a photo** (rear camera opens) → photo appears in the list → Create Notes works.
- **A4 Repeated camera capture**: take 3 photos in a row; all 3 are listed. Note if Chrome reloads after returning from the camera – then the "Android closed PageWise" message must appear and earlier pages must still be there.
- **A5 Camera cancel / permission denied** (deny camera permission for Chrome) → clear message, gallery still works.
- **A6 Large photo**: a photo at the phone's maximum resolution (48–108 MP phones: use the highest setting) → either processed or a clear "very large / lower the camera resolution" message; app stays responsive.
- **A7 Digital PDF** (≤25 MB) and **A8 scanned PDF** (≤25 MB) → notes; **A9 multi-page PDF** (40+ pages) → first 20 pages, Continue works.
- **A10 Low-memory recovery**: open many Chrome tabs, then process a scanned PDF → either success or the memory message with Retry; completed pages are kept after Retry/reload.
- **A11 Interrupted processing**: start 5 photos, press Cancel, then Retry; and separately refresh mid-way → completed pages return.
- **A12 Airplane mode after setup**: wait for Offline ready ✓ online, close Chrome, enable airplane mode, reopen, process a photo and a scanned PDF, save, reopen.
Only when A1–A12 and M1–M10 pass may the status change to GO.
