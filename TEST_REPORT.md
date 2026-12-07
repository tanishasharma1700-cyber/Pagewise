# PageWise – Test Report (Android upload / low-memory repair)
Executed in this environment on 27 Nov 2026. Numbers come from runs; nothing is inferred.

## Summary by category
**A. Executed and passed:** unit 26/26 · browser (stub OCR/PDF engines, Chromium mobile emulation) 108/108 · real-document integration (real PDF.js 6.2.108 + native Tesseract 5.3.4 behind an adapter) 21/21 · offline setup with mock CDN and network shut down 20/20.
**B. Executed and failed in the final runs:** none. During this round the browser suite failed twice because of test-harness mistakes (helper canvases counted as app canvases; same-name reuse) – corrected in the tests, assertions not weakened.
**C. Not executable here:** anything on a physical Android phone; the real CDN downloads; Tesseract.js; the pinned PDF.js 3.11.174; Firefox/Safari; real camera hardware; real low-memory conditions.
**D. Manual:** `RELEASE_CHECKLIST.md` (A1–A12 for Android, M1–M10 general).
Commands: `npm test` · `python3 tests/browser.test.py` · `python3 tests/integration-real.test.py` · `python3 tests/offline-setup.test.py`.

## Important: what the automated tests do NOT prove about Android
The reported failures (uploads failing, "Take a photo" failing, Android low-memory termination) happened on real phones. They were **not reproduced** here, so the root cause is **unconfirmed**. Changes were made against the plausible causes: full-resolution photo decoding (previews and a 2400 px working size), several photos decoded at once, a new OCR engine per image, the OS killing the page while the camera app was open, and hidden file inputs. Playwright's file chooser checks that the *buttons and inputs behave correctly in Chromium*; they say nothing about Android's camera app, gallery picker, permission dialogs or memory limits. **Do not treat any Android item as verified.**
Memory itself was not measured; the tests check *behaviour that reduces memory* (one image at a time, ≤1700 px working size, 96 px previews, all canvases released, shared OCR engine closed after each run).

## Behaviour added this round and how it was tested
| Requirement | Implementation | Evidence |
|---|---|---|
| Gallery upload, JPG/JPEG/PNG/WebP, multiple, reusable input | `Choose photos or PDFs` button → visually-hidden input (`image/*,application/pdf`); input value reset after each selection | K17b, K18, K18b (Chromium file-chooser) |
| Take Photo, rear camera, gallery fallback, cancel/permission message, repeated capture | `Take a photo` button → `capture=environment` input, same queue; no-selection message with permission hint | K17, K17b, K19 (emulation) |
| Page killed while camera open | marker stored when a picker opens; next load explains and keeps saved pages | K20 (simulated marker) |
| HEIC/HEIF, size, unreadable image | specific messages; limits 30 MB image, 25 MB PDF, 64 MP, 20 files per list | K4, K5 |
| Low memory: sequential, ≤1700 px, small previews, release resources, worker closed after run, memory-error message, work preserved | `prepImg`, `makeThumb`, `create`, `errMsg` | K3, K16, K16b, K21, K21b, K22 |
| PDF: 25 MB limit, 20-page batches with Continue, scaled page render, page cleanup, password/damaged messages | `doPdf`, `drawQueue` | K6, K7, R7, R7b (real PDF.js) |
| Android Back button | tab history via `#hash` | K23 |
| Storage unavailable message | `saveDraft` toast | code path only; quota failure not simulated |
| Airplane-mode processing after setup | unchanged setup + caches | offline suite S4 (mock CDN) |

## Not tested
Real camera/gallery/permissions, real low-memory kills, 12–50 MP photos (largest tested: 6000×4000 canvas), password-protected and rotated-page PDFs with real files, blurry/dim photos beyond one noisy sample, quota-exceeded behaviour, repeated processing for memory leaks over time.

## Unit tests (26)
| File | Test |
|---|---|
| core.test.js | sentence splitting keeps abbreviations, initials, decimals; joins hyphenated words |
| core.test.js | headings detected with levels; page numbers ignored |
| core.test.js | extraction: dates, definitions, places, numbers |
| core.test.js | notes never invent text: every bullet is a verbatim source sentence |
| core.test.js | Q&A mode labels generated content; says so when nothing can be generated |
| core.test.js | page references appear only with multiple pages |
| core.test.js | quiz: answers present, no duplicate options, answer not leaked, matches have 4 pairs |
| core.test.js | quiz: returns nothing when the text is too small (no invented content) |
| core.test.js | quiz true/false: answer is consistent with the source |
| core.test.js | timeline: chronological data, multi-year sentences flagged for verification |
| core.test.js | flashcards built only from source sentences |
| core.test.js | flowchart operations |
| core.test.js | import: valid project round-trips |
| core.test.js | import: rejects foreign/invalid files |
| core.test.js | import: hostile values are neutralised (SVG/HTML injection via ids, coordinates, images) |
| core.test.js | import: size limits and legacy flowchart format |
| core.test.js | full study notes: structure, source content, labelled questions, honest when headings/questions are impossible |
| core.test.js | exam notes: short/long answer questions are labelled and answers are source sentences; honest when impossible |
| core.test.js | import keeps page source labels (pdf-text / ocr / edited) and drops unknown ones |
| sw.test.js | install: precaches app shell and libraries; a failed download does not abort install |
| sw.test.js | same-origin: network-first, stores only valid responses |
| sw.test.js | same-origin requests revalidate (bypass stale HTTP cache); precache requests use cache reload |
| sw.test.js | offline: cached files and navigation fall back to the cached page; unknown files fail cleanly |
| sw.test.js | libraries: cache-first, no network when cached, invalid responses not stored |
| sw.test.js | activate: removes old shells, migrates legacy library cache, keeps libraries, never touches IndexedDB |
| sw.test.js | no-cors library requests (importScripts / script tags) are re-requested in CORS mode so they can be cached; fall back to the original if CORS fails |

## Browser tests (108/108)
| Check | Result |
|---|---|
| A1 no JS errors on load | PASS |
| A2 manifest valid, relative start_url/scope | PASS |
| A3 icon icon-192.png served | PASS |
| A3 icon icon-512.png served | PASS |
| A3 icon icon-maskable-512.png served | PASS |
| A3 icon icon.svg served | PASS |
| A4 192px icon has 192x192 pixels | PASS |
| A5 service worker scope is /pagewise/ | PASS |
| A6 fresh install created shell+libs caches | PASS |
| A7 shell cache holds every app file | PASS |
| C summary notes non-empty, disclaimed | PASS |
| C short notes non-empty, disclaimed | PASS |
| C medium notes non-empty, disclaimed | PASS |
| C detailed notes non-empty, disclaimed | PASS |
| C cbse notes non-empty, disclaimed | PASS |
| C rev notes non-empty, disclaimed | PASS |
| C qa notes non-empty, disclaimed | PASS |
| C8 Q&A questions labelled, answers marked from-text | PASS |
| C9 extract dates result | PASS |
| C9 extract defs result | PASS |
| C9 extract places result | PASS |
| C9 extract nums result | PASS |
| D0 flashcard flips to a different answer | PASS |
| D0b remembered mark stored | PASS |
| D0c difficult mark stored | PASS |
| D1 all four MCQ/TF/match kinds generated | PASS |
| D2 correct answers: every one marked correct, source shown | PASS |
| D3 score equals number of questions | PASS |
| D4 wrong answers: all flagged wrong, correct one revealed | PASS |
| D5 score is 0 and retry offered | PASS |
| D6 retry restarts with exactly the failed questions | PASS |
| E1 save creates project | PASS |
| E2 duplicate name gets suffix, original untouched | PASS |
| E3 opening restores that project text | PASS |
| E4 rename | PASS |
| E5 search by content finds only matching project | PASS |
| E6 delete cancelled keeps project | PASS |
| E7 delete confirmed removes from list AND IndexedDB | PASS |
| F1 autosave wrote the latest text to IndexedDB | PASS |
| F2 draft restored after refresh | PASS |
| G0 test project has flow, timeline, cards, notes, quiz progress | PASS |
| G1 export is a valid PageWise JSON file | PASS |
| G2 import restores pages, flow, timeline, cards, notes, mode and quiz progress exactly | PASS |
| H1 SVG export is well-formed XML with one rect per node | PASS |
| H2 flowchart PNG valid, non-trivial size | PASS |
| H3 timeline PNG valid | PASS |
| H4 TXT export equals disclaimer + the notes shown | PASS |
| H5 HTML export is a standalone document | PASS |
| I1 hostile import executes nothing | PASS |
| I2 foreign JSON rejected with message | PASS |
| I3 oversized file rejected | PASS |
| K0 small preview thumbnails (data URLs, not full-size images) shown for queued images | PASS |
| K0b removing a preview shrinks the queue | PASS |
| K0c rotate control turns the preview | PASS |
| K1 JPG-less run: PNG + WebP become pages, notes created and shown (not just text) | PASS |
| K1b generated notes contain the extracted source text and all structured sections | PASS |
| K1c pages labelled as OCR text | PASS |
| K2 camera input queues a photo (capture=environment) | PASS |
| K2b camera photo processed | PASS |
| K3 6000x4000 photo downscaled to <=1700px before OCR | PASS |
| K4 unsupported, oversized and empty files are rejected with clear messages and nothing is queued | PASS |
| K5 damaged image: clear error, no false success, other file still processed | PASS |
| K6 PDF page 2 fails: skipped with message; text page + scanned page kept and labelled | PASS |
| K7 45-page PDF is read in batches of 20 with a Continue button (20 -> 40 -> 45); the queue empties at the end | PASS |
| K8 cancel: stops promptly, says cancelled, creates no notes, keeps unprocessed files queued | PASS |
| K9 OCR finds no text: warning shown, no success, no notes, Retry offered | PASS |
| K9b Retry succeeds and creates notes | PASS |
| K10 first-time OCR while offline: understandable message, no success | PASS |
| K11 page reorder | PASS |
| K11b select none / selected count | PASS |
| K11c select all | PASS |
| K11d editing marks the page as user-edited | PASS |
| K12 exam notes: short-answer questions labelled auto-generated | PASS |
| K13 notes are editable and the edit shows in the rendered notes | PASS |
| K13b TXT export includes the user edit | PASS |
| K13c Markdown export valid (headings, bullets, disclaimer, edit) | PASS |
| K13d Share button hidden when the browser has no share API (no dead button) | PASS |
| K13e regenerating asks before discarding edits (cancel keeps them) | PASS |
| K14 project duplication creates a separate copy | PASS |
| K15 drag-and-drop adds files to the queue | PASS |
| K17 "Take a photo" opens the chooser in single-photo mode with capture=environment (rear camera) | PASS |
| K17b repeated captures with the same file name both enter the queue (input is reusable) | PASS |
| K18 gallery button opens a multi-select chooser that accepts all images and PDFs | PASS |
| K18b multiple selected photos are all queued, none silently dropped | PASS |
| K19 camera cancelled / not opened: explanatory message with permission hint and gallery fallback | PASS |
| K20 after Android kills the page during the camera, the next load explains it and clears the marker | PASS |
| K16 out-of-memory on the 2nd photo: friendly message, earlier and later pages kept, notes still made, Retry offered | PASS |
| K16b Retry after the memory error completes the missing page | PASS |
| K21 low-memory hygiene: after processing 3 photos every canvas the app created (scaling, thumbnails, previews) has been released | PASS |
| K21b photos are processed strictly one after another (never more than one OCR call at once) | PASS |
| K22 page reloaded in the middle of processing: pages already read are restored from the autosaved draft | PASS |
| K23 browser/Android Back button returns to the previous tab instead of leaving the app | PASS |
| J1 Delete All removes projects, draft, caches (incl. OCR-data caches), Tesseract DB and preferences | PASS |
| J2 Delete All leaves other sites/apps on the same origin untouched | PASS |
| B1 360px: no horizontal overflow and no browser zoom-out on any tab | PASS |
| B2 360px: nav/primary buttons >=40px tall | PASS |
| B1 390px: no horizontal overflow and no browser zoom-out on any tab | PASS |
| B2 390px: nav/primary buttons >=40px tall | PASS |
| B3 flowchart node moves with a real touch drag | PASS |
| B1 412px: no horizontal overflow and no browser zoom-out on any tab | PASS |
| B2 412px: nav/primary buttons >=40px tall | PASS |
| L1 update: new app.js is used on the very next load, saved project kept | PASS |
| L2 SW update: old shell removed, new shell present, library cache kept | PASS |
| L3 offline reload after update: app loads, saved project available | PASS |
| M1 after closing and reopening the browser the saved project is still there | PASS |
| M2 reopened browser, offline: app and project load | PASS |
| Z1 no JavaScript errors in any run | PASS |
| Z2 no 4xx/failed requests for own assets | PASS |

## Real-document integration (21/21)
| Check | Result |
|---|---|
| R1 real OCR of bio.png: >=80% of key terms recovered, labelled OCR | PASS |
| R1 real OCR of hist.jpg: >=80% of key terms recovered, labelled OCR | PASS |
| R1 real OCR of hist.webp: >=80% of key terms recovered, labelled OCR | PASS |
| R1 real OCR of bio_photo.jpg: >=80% of key terms recovered, labelled OCR | PASS |
| R2 notes generated from the real OCR text contain source sentences and every structured section | PASS |
| R3 multiple images in one run: 3 pages, notes created | PASS |
| R4 digital 3-page PDF: text extracted by real PDF.js, labelled PDF text, no OCR used | PASS |
| R5 scanned 2-page PDF: rendered by real PDF.js, OCR applied, labelled OCR | PASS |
| R6 mixed upload (digital PDF + scanned PDF + photo): 6 pages in order with correct source labels | PASS |
| R7 60-page PDF: first batch of 20 pages read page by page, Continue offered | PASS |
| R7b Continue reads the next 20 pages (40 in total, in order) | PASS |
| R8 corrupt PDF and garbage image: clear errors, no success message, nothing invented | PASS |
| S1 page selection: unselected page is excluded from notes, selected page is included | PASS |
| S2 user edit is labelled and kept apart from OCR text | PASS |
| S3 flashcards generated from the document | PASS |
| S3b card flips to the source sentence | PASS |
| S4 quiz generated | PASS |
| S5 quiz scored 100% when all answers are correct | PASS |
| S6 after refresh the saved project is listed | PASS |
| S7 reopened project restores pages (with source labels), notes, cards and quiz result exactly | PASS |
| S8 no JavaScript errors during real-document runs | PASS |

## Offline setup, mock CDN (20/20)
| Check | Result |
|---|---|
| S1a before any download the status is NOT "Offline ready" | PASS |
| S1b Offline ready appears only after all 8 checks are verified | PASS |
| S1c worker, WASM core, language data and PDF assets really are in Cache Storage (incl. engine variant prefetch) | PASS |
| S1d photo -> real OCR -> notes works online after setup | PASS |
| S1e privacy: third-party host only received GET requests for the asset files; the photo went only to the local OCR adapter | PASS |
| S5 indicator shows Offline while status stays Offline ready ✓ | PASS |
| S7 eviction of the library cache is detected and Retry/Check again restores readiness | PASS |
| S7b after eviction the status drops to Not offline-ready (never a stale "ready") | PASS |
| S2a download failure: "Setup incomplete", missing item named, Retry button shown, never Offline ready | PASS |
| S2b Retry downloads completes the setup | PASS |
| S3a truncated language file (HTTP 200 error page) is detected by size verification | PASS |
| S3b Retry purges the bad cached file and downloads a good one | PASS |
| S6a insufficient storage: clear explanation, recovery button, Retry, not ready | PASS |
| S6b no large download was started | PASS |
| S6c "Manage storage" opens the Library | PASS |
| S4a the app server and the CDN are really shut down (connections refused) | PASS |
| S4b browser restarted with no network: app loads from cache and still says Offline ready ✓ | PASS |
| S4c CDN and app hosts are unreachable from the page | PASS |
| S4d OFFLINE: photo -> OCR -> structured notes with the network disabled | PASS |
| S4e OFFLINE: notes saved locally and listed in the Library | PASS |
