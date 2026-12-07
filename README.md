# PageWise
Free, browser-based study workspace. A student adds photos or PDFs of textbook or class-note pages, presses **Create Notes**, and gets editable, structured notes with a revision summary and practice questions, plus flashcards, quizzes, timelines and flowcharts. No account, no backend, no AI service, no ads or tracking.

**Entry point:** `index.html`. Deploy: see `DEPLOYMENT_GUIDE.md`.

## How it works
1. **Scan** – add JPG/PNG/WebP photos (file picker, camera, drag-and-drop) or PDFs. Check previews, rotate or remove images, press **Create Notes**. Digital PDFs use their text; photos and scanned PDFs are read by OCR (Tesseract.js) on your device. Progress, Cancel and Retry are shown; failures are reported, never hidden.
2. Each page is labelled **PDF text**, **OCR text** or **edited by you**. Correct the text, include/exclude, reorder or remove pages (Undo available).
3. **Notes** – Complete study notes (main topic, subtopics, detailed notes, definitions, key concepts, dates/events, people/places, quick revision summary, practice questions), summary, short/medium/detailed, CBSE-style, revision, exam preparation, Q&A. Edit them, export TXT / Markdown / HTML / print, share where supported.
4. **Extract, Flowchart, Timeline, Cards, Quiz** – built from your text; edit freely.
5. **Library** – autosaved drafts, saved projects, duplicate/rename/search/delete, JSON backup and import, storage usage and backup reminders.

## What it is not
The notes engine uses fixed rules (keyword scoring, patterns), **not AI**. Notes are sentences copied from your pages; questions and name lists are auto-generated and labelled. Nothing is checked against a syllabus. OCR is English-only and never perfect; handwriting is read poorly.

## First use and offline
**First visit: internet required once.** PageWise automatically downloads and tests its OCR and PDF engines (about 25 MB), then shows **Offline ready ✓** only after verifying every file in storage. Failures show what is missing and a **Retry downloads** button; low storage gets an explanation and a recovery option. **Afterwards** you can use airplane mode: upload photos, use the camera, process digital and scanned PDFs, generate notes and open saved projects. Tested with a mock CDN and the network physically disabled; **not yet tested with the real CDN files or on a real phone** (see `TEST_REPORT.md`).

## Data
Stored only in your browser (IndexedDB). Clearing site data erases it – export backups. See `docs/PRIVACY.md`.

## Tests
`npm test` (26 unit tests) · `python3 tests/browser.test.py` (108 browser checks, stub OCR/PDF engines) · `python3 tests/integration-real.test.py` (21 checks, real documents, real PDF.js, native Tesseract OCR) · `python3 tests/offline-setup.test.py` (20 checks, mock CDN, network shut down). Results and gaps: `TEST_REPORT.md`. Status per feature: `FEATURE_MATRIX.md`. Audit: `PRODUCTION_AUDIT.md`. Licences: `LICENSES.md`.

## Release status
**NO-GO for public launch** until the physical-Android checks A1–A12 in `RELEASE_CHECKLIST.md` pass; the Android upload, camera and low-memory problems were addressed but could not be reproduced or verified on a real phone here.
