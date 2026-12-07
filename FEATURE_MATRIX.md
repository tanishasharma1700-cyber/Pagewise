# PageWise – Feature Matrix
Status: **Done+tested** (automated test executed) · **Done, partly tested** · **Incomplete** (works partly, gap stated) · **Not implemented**. Test codes: U unit, B browser (stub engines), I real documents (see TEST_REPORT.md).

## Import
| Feature | Status | Evidence / gap |
|---|---|---|
| File picker: PDF, JPG, JPEG, PNG, WebP | Done+tested | B, I |
| Camera / gallery (`capture` input) | Done, partly tested | B checks the input and processing path; the native camera app was not tested |
| Drag-and-drop (desktop) | Done, partly tested | B uses a synthetic drop event |
| Preview of imported files | Incomplete | Images show thumbnails; PDFs show a PDF icon only, no page preview before processing |
| Page count | Incomplete | Shown after extraction ("n of m pages selected"); not before |
| Select / select all / none, remove, reorder pages | Done+tested | B, I (applies to extracted pages, not before OCR) |
| Rotate | Incomplete | Images, before OCR (preview + canvas rotation); effect on OCR not verified; PDFs not supported |
| Digital PDF text | Done+tested | I (real PDF.js 6.2.108) |
| Scanned PDF and photo OCR | Done+tested with native Tesseract; **Tesseract.js untested** | I |
| Progress, cancel, retry, clear errors, no false success | Done+tested | B, I |
| Source labels PDF text / OCR text / edited by you | Done+tested | B, I, U |
| Large PDFs | Done, partly tested | 60-page test reads 40 pages; real memory on phones not measured |
## Generation
| Feature | Status | Evidence / gap |
|---|---|---|
| Detailed notes (full, detailed) | Done+tested | U (every bullet verbatim from source), I |
| Summary, quick revision | Done+tested | U, B |
| Exam preparation (short + long answer questions) | Done+tested | U, B; questions auto-generated, answers are source sentences |
| Flashcards: flip, next/prev, known/difficult, shuffle | Done+tested | B, I |
| Review difficult cards only | Not implemented | Marks are stored; no filtered review mode |
| Quiz: multiple choice, true/false, matching, explanations, score, retry | Done+tested | U, B, I |
| Quiz: fill-in-the-blank | Not implemented | Blank-filling questions appear only in the printed notes |
| Timeline with page references and uncertainty warning | Done+tested | U, B |
| Flowchart: build, edit, delete, connect, touch drag, SVG/PNG | Done+tested | U, B (real touch drag) |
| Concept maps (automatic relations) | Not implemented | Flowchart connects headings/sentences in sequence only |
| Honest messages when material is insufficient | Done+tested | U |
## Workspace and storage
| Feature | Status | Evidence / gap |
|---|---|---|
| Save, open, rename, search, delete (confirm), duplicate | Done+tested | B |
| Autosave, refresh recovery, backup reminder, storage usage | Done+tested | B, I |
| Dashboard, "new project" screen, search inside notes | Not implemented | Library tab acts as project list |
| Editable notes | Done+tested | B |
## Offline and export
| Feature | Status | Evidence / gap |
|---|---|---|
| Saved projects, notes, cards, quiz, timeline, flowchart offline | Done+tested | B, O (network shut down, browser restarted) |
| Automatic first-visit download of PDF.js, Tesseract.js, worker, WASM core, English data; functional self-test; verification before "Offline ready" | Done+tested with a mock CDN; **real CDN unverified** | O: S1–S3, S6, S7 |
| Retry downloads; incomplete/truncated file detection and purge; storage-space check with recovery; Online / Offline / Offline ready indicator | Done+tested (mock CDN) | O |
| Offline OCR and notes with the network disabled | Done+tested (native Tesseract behind adapter, mock assets); **Tesseract.js offline on a real phone untested** | O S4 |
| Offline PDF reading with real PDF.js after setup | Not verified | O uses a PDF.js stand-in; I (real PDF.js) ran online |
| TXT, Markdown, HTML, JSON export; JSON import with validation | Done+tested | B |
| Print / PDF | Done, partly tested | Uses the browser print dialog; output not inspected |
| Native share | Done, untested | Button hidden when unsupported |
| Copy whole notes | Done+tested | B (copy of individual sections is not implemented) |
## Design, security, accessibility
| Feature | Status | Evidence / gap |
|---|---|---|
| Responsive layout 360/390/412 px, no horizontal overflow or zoom-out | Done+tested | B |
| Bottom navigation, modal dialogs, full design-system rework | Not implemented | Existing pastel design kept; confirmations use native browser dialogs |
| Keyboard/screen-reader basics (roles, labels, focus ring) | Done, partly tested | No screen-reader or automated accessibility audit run |
| Import/file validation, SVG/HTML injection protection | Done+tested | U, B |
