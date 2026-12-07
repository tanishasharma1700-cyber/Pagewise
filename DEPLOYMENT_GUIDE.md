# PageWise – Deployment Guide
**Entry point:** `index.html` at the repository root. **No build step, no terminal needed.**
## 1. GitHub Pages under /pagewise/
1. Sign in at github.com → **New repository** → name it exactly `pagewise` → Public → Create.
2. **Add file → Upload files**. Unzip `FINAL_PAGEWISE.zip` and drag the *contents* (not the folder) in: `index.html`, `app.js`, `core.js`, `style.css`, `service-worker.js`, `manifest.json`, `icon*.png/svg`, `README.md`, the `docs`, `tests` folders and the `.md` reports. Commit to `main`.
3. **Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: `main`, folder `/ (root)` → Save.**
4. Wait ~1 minute, open `https://USERNAME.github.io/pagewise/`. All paths are relative; the service worker scope and manifest `start_url` are `./`.
5. Update: upload changed files again; app files refresh on the next online load; projects and downloaded OCR data are kept.
## 2. First visit (internet required, once)
Open the site online. After ~3 seconds PageWise downloads, caches and **tests** everything it needs: app files, PDF.js + its worker, Tesseract.js, the OCR worker, the WebAssembly core (and its engine variants, best effort) and the English language data (about 25 MB in total; skipped automatically if the browser asks to save data). It then reads a tiny test PDF and a tiny test image with the downloaded engines. The Scan tab lists 8 checks; the header shows **Offline ready ✓** only when all are verified in storage. If a download fails or a file is incomplete the header says **Setup incomplete**, the missing item is shown with ⬜, and **Retry downloads** repeats only what is needed (damaged cached files are deleted first). If the device has less than 80 MB free, setup does not start; an explanation and a **Manage storage** button (opens the Library to export/delete projects) are shown.
## 3. Later visits (no internet needed)
The app loads from cache, so airplane mode works: photos, camera, PDFs (digital and scanned), notes, flashcards, quizzes, timelines, flowcharts and saved projects. The header shows Online / Offline and Offline ready independently. No document or photograph is sent to any server; the only requests to third-party hosts are GET downloads of the engine files (checked by test).
## 4. Browser requirements
Recent Chrome/Edge/Firefox; HTTPS (GitHub Pages provides it) for the service worker and install.
## 5. Manual acceptance tests (required before public launch)
A. **Real OCR (phone, online):** photograph a printed page (JPG), a PNG screenshot and a WebP; press Create Notes; check text and notes. Try handwritten notes and note the quality.
B. **Offline (decisive test):** open the live site online, wait for **Offline ready ✓** (if it stays at "Setup incomplete", note which item is ⬜ and report it – a real file name or size differs from the assumptions). Then close the browser completely, switch on airplane mode, reopen, take a photo and create notes, open a scanned and a digital PDF, save, reopen.
C. **PDFs:** a text PDF, a scanned PDF, a 60+ page PDF (prompt), a password-protected PDF (message).
D. **Android:** install from the Chrome menu; camera capture; export TXT/MD/JSON/PNG appear in Downloads; drag a flowchart box with a finger; no sideways scrolling at 360 px.
E. **Live site:** open DevTools console/network on the live URL: no errors, no 404s.
F. **Update:** deploy a small change, open the installed app twice → new version, projects intact.
G. **Optional hardening:** add `integrity` (SRI) hashes to the two `<script>` tags: `curl -sL URL | openssl dgst -sha384 -binary | openssl base64 -A`.
