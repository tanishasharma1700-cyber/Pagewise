# Changelog (internal release 1.0.0-rc)
## Added
Create Notes workflow (queue, previews, rotate/remove, progress, cancel, retry); complete study notes engine (main topic, subtopics, detailed notes, definitions, key concepts, dates/events, people/places, revision summary, labelled practice questions); exam-preparation mode; page source labels (PDF text / OCR text / edited); page select/reorder/remove with undo; drag-and-drop; editable notes; Markdown export and native share; project duplication; hybrid offline setup (explicit download, PDF and OCR self-tests, size verification, retry with purge, storage check, Online/Offline/Offline-ready status); import validation (`PW.clean`); storage usage and backup reminders; autosave with recovery; About/Privacy.
## Fixed
Blank dynamic buttons; SVG/HTML injection through imported projects; uncommitted IndexedDB writes; premature autosave status; service-worker staleness (HTTP cache) and uncacheable worker scripts; cached error pages; Delete All affecting other apps; mobile zoom-out from a wide dropdown; toasts blocking taps; partial-PDF failures missing from summaries; quiz answer leaks and duplicate options; wrong English-data host in the privacy text (corrected after a web check).
## Dependencies
Unchanged: Tesseract.js 5.1.1, PDF.js 3.11.174 (CDN, no SRI). Test-only: Playwright, Pillow, ReportLab, native Tesseract, pdfjs-dist 6.2.108.
## Known limitations
Real CDN files/sizes, Tesseract.js and physical-device behaviour unverified; no CSP/SRI; rule-based extraction (not AI); English OCR only; poor handwriting recognition; no fill-in-the-blank quiz type, difficult-card review mode, dashboard, bottom navigation, automatic concept maps or PDF page rotation; see `FEATURE_MATRIX.md`.

## Android upload / low-memory repair
Added: dedicated Choose and Take-a-photo buttons with reusable, visually-hidden inputs (`image/*`); explicit HEIC/HEIF message; 20-file list, 30 MB image / 25 MB PDF / 64 MP limits; 1700 px working image size with dimension sniffing and resize-on-decode; 96 px preview thumbnails (no full-size previews); release of every canvas/bitmap; OCR engine closed after each run and recreated after any OCR error; PDF reading in batches of 20 pages with Continue; scaled PDF page rendering; friendly memory/storage/PDF messages; immediate draft save after each page; recovery message after Android kills the page during a picker; Android Back button support via tab history; camera/permission cancel message.
Changed: removed the 40-page prompt and the 2400 px image size; PDF limit 150 MB → 25 MB.
Fixed: previews and thumbnails no longer decode full-size photos; removed unused `thumb` code.
Dependencies: none changed.
Known limitations: real-Android behaviour, the true cause of the reported crashes, and real memory use are unverified; camera permission failures can only be inferred (no selection) because the system camera app handles permission; HEIC is not converted.
