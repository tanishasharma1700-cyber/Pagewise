# PageWise – Privacy
**What stays on your device:** pages you import, extracted text, notes, flowcharts, timelines, flashcards, quiz progress and saved projects are processed in your browser and stored in this browser's IndexedDB. Small preferences (date of last backup) use localStorage. The code contains no function that sends any of this to a server (verified by reading every `fetch`/network call; see the audit report). This is a code review, not a packet capture.

**What is downloaded:** on first use the app loads third-party libraries from public hosts. Like any website, these hosts can see your IP address, browser type and the file requested, but they are not sent your documents.
| Host | Purpose |
|---|---|
| cdn.jsdelivr.net | Tesseract.js (OCR engine), its worker and core, and the English language data (package `@tesseract.js-data/eng`, per the Tesseract.js documentation; **the exact request was not captured on the real network**) |
| cdnjs.cloudflare.com | PDF.js and its worker |
Your own host (e.g. github.io) also serves the app files and, like any web host, may keep ordinary access logs.

**Not collected:** no accounts, analytics, advertising, cookies or tracking. No API keys exist in the code.

**Deleting data:** Library → Delete removes a project. About → *Delete all PageWise data on this device* removes PageWise's projects, drafts, caches (including downloaded OCR data), preferences and service worker, and leaves other sites' data on the same address untouched. Browser "clear site data" does the same.

**Backups:** exported JSON files contain your full text and (small) page thumbnails and are not encrypted; store them as carefully as the original material.
