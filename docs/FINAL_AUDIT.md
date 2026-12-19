> Historical audit snapshot (before the trained model was delivered). Finding C1 is resolved locally: the model files exist but are intentionally not committed. Current results: README → Actual results.

> Historical notes. See docs/READING_UPDATE.md in the project root for current integration and evaluation status.

# MUSEUM 360 — final audit and demonstration readiness

**Audit date:** 2026-12-17 (Cairo)
**Base:** `main` at `a95677eefeb9aa3be204d71590a9e23aa58536a8`
**Team integration:** `ai/translation` at `fd475f941ae4c45d18bb493eaa386ea0fa741f45` merged into a separate `audit/demo-readiness` branch. Detection was already merged into main. `ai/reading-sequence` was at the initial project commit `a1ea9e9`, with no separate changes. The existing team branches, notebooks, datasets, and weights were not overwritten.

## Executive disposition

**Management application: ready for a local classroom demonstration**, subject to the usual rehearsal on the actual presentation machine. **Full real-image AI demonstration: blocked** by external trained weights/class map and corpus availability. A working UI, simulated contract-test boxes, and repository evaluation reports are not proof of trained-model performance.

The active project is not a React/Flask/cloud service: it is a standard-library Python loopback HTTP server, HTML/CSS/JavaScript and local JSON persistence. The original separately maintained PySide6 GUI remains a legacy prototype; the browser is the supported demo entry point. The audit used a fresh clone; no user's saved museum data was read or changed.

## 1. Architecture and all pages

```text
Browser: index.html + app.css + app.js (nine pages)
   | GET /api/state, GET /api/search, POST /api/action
   v
museum360/web/server.py (local-only HTTP, request validation, locks)
   |                              |
   v                              v
MuseumSystem                  Hieroglyph status / analyze (raw image)
   |                              |
   +-- service managers           +-- PIL upright bounded image decode
   |   +-- custom structures      +-- detection.detect (OpenCV + YOLO)
   |   +-- history / Undo         +-- reading.reading_order (heuristic)
   |   +-- JSON atomic replace    +-- ordered Gardiner sequence
   v                              +-- TranslationEngine (corpus retrieval)
 data/museum.json                 +-- preview, boxes, sequence, evidence, text
                                     models/hieroglyph/ (local external artifacts)
```

| Page | Real implementation / data structure | Tested visible actions |
|---|---|---|
| Dashboard | MuseumSystem aggregates; linked event records, derived charts/stats | Navigation, Add Artifact quick action, recurring schedule displayed |
| Artifacts | Linked list, linear search, gallery/storage placement | Create, edit, search, move to hall/storage, delete, invalid form |
| Galleries & Exhibitions | StaticArray of halls, Grid2D of cells | Create, edit, place artifact on free showcase, send to storage, remove empty hall |
| Visitors | LinkedQueue FIFO, admitted linked list, weekly array | Register/admit, add tour, rotate CircularQueue |
| Restoration | LinkedQueue waiting, linked lists active/completed | Submit, start next, complete |
| Storage | StaticArray fixed shelves | Move artifact to a shelf; occupied shelf routes to exhibit dialog |
| Time Capsule | Linked list, optional artifact reference | Archive/delete, search API, story reader |
| Activity History | LinkedStack persisted actions | Undo all 20 browser operations; start state recovered except monotonic ID counters |
| Hieroglyph AI | Optional image pipeline and TranslationEngine | File preview, missing-model errors, fixture analysis, box selection, ordered table, RTL Arabic |

The desktop UI has eight corresponding management pages and a legacy placeholder class that is **not routed**. The browser and desktop share services; they should not run concurrently against the same save file.

APIs are all same-origin: `GET /`, static assets, `GET /api/state`, `GET /api/search?kind=artifacts|stories&q=...`, `POST /api/action` (JSON), `GET /api/hieroglyph/status`, `POST /api/hieroglyph/analyze` (raw bytes plus query options). No framework server, external database, API key, or online AI service is required at runtime.

## 2. Prioritized findings and implemented fixes

Priority reflects impact on the requested live integrated demonstration. “Resolved” denotes the specific reported issue, not a blanket security or performance certification.

| ID | Priority | Confirmed issue at base | Resolution / current status |
|---|---|---|---|
| C1 | Critical **for AI only** | No `best.pt`, `class_map.json`, `corpus.json`, or metrics tracked. No genuine real-image inference or translation can be verified. | **Open external dependency.** Management boots normally; status lists missing files and optional corpus; analyze fails with truthful 503. |
| H1 | High | Invalid shelf index raised after releasing previous hall/shelf, leaving cross-structures inconsistent. | Validate target before release. Regression checks state unchanged after negative, oversized, fractional, boolean indices. |
| H2 | High | Bad bodies, types, missing fields, invalid hall index, and unbounded/negative Content-Length could crash the handler, hang or mutate invalid values. | Bounded request reader, JSON object/type validation, explicit 4xx handling and connection close, gallery index validation, artifact string validation and optional update fields preserved. |
| H3 | High | Static file containment used unsafe string-prefix comparison; sibling directories sharing the prefix were accepted. Local service lacked Host/Origin checks against hostile browser requests. | Realpath + commonpath, percent decoding, localhost Host/Origin validation, cross-site request rejection, bounded bodies, no-sniff/frame headers. Tested traversal and cross-origin rejection. |
| H4 | High | Web inference duplicated detector prediction with a different threshold, unnormalized class names and different processing. Presence of weights alone marked AI ready. | Web and CLI now share detector and canonical codes. Status checks dependencies/class map; runtime validates trusted checkpoint task and embedded class-ID map; caches loaded weights under lock. |
| H5 | High | Partial nearest corpus match could populate transliteration and translation and be labeled “certain”; team translation engine existed only on branch. | Merge owner branch as-is; adapter invokes TranslationEngine. Only unambiguous exact matches with sufficient sign confidence show retrieved text. Nearby record is separate; all output unverified. |
| H6 | High | Image bytes cap did not limit decoded pixels, malformed image or EXIF/alpha preview could mismatch boxes; invalid layout silently fell through. | Decode upright, flatten transparency, enforce formats/12 MB/20 MP, reject invalid options, optional shared enhancement, upright preview of exact detector geometry. |
| H7 | High | Frontend search hid rows but could keep a previously selected artifact; action failure could lose user input or crash without a clear error. | Select only visible result, preserve search focus and prevent stale query renders, catch fetch errors, avoid concurrent submits, keep invalid inline/dialog values, initial loading/retry. |
| M1 | Medium | Corrupt optional JSON files could break status/inference, missing corpus not explained. | Validate compatible fields and simple Gardiner tokens; degrade to detection-only if corpus unavailable. Invalid/absent metrics produce status warning, no invented numbers. |
| M2 | Medium | AI result table omitted cartouche detections altogether; outline could capture clicks intended for contained glyphs. | Cartouches listed but excluded from sequence; outline-only pointer events; synchronized table and box highlighting, sequence and metadata visible. |
| M3 | Medium | No phone-format check for misplaced '+'; dashboard “upcoming” events could be past. | Allow optional leading '+' and digits only; filter past dashboard events, honest empty state. |
| M4 | Medium | Desktop-only layout widths overflowed mobile; search inputs lost focus on each debounce. | Responsive sidebar, stacked cards, local grid/table scrolling, preserve hall grid coordinates; tested at 390px. Keyboard access for clickable tiles/rows/quick actions. |
| M5 | Medium | Historical story links became a blank dash after linked artifact deletion. | Display archived artifact ID when historical referenced record is missing; story itself preserved. Undo restores link. |
| M6 | Medium | Startup hard-coded save path; no clean rehearsal file/port option; corrupted local JSON failed with a traceback. | CLI `--data-file`, `--port`, `--no-browser`; optional `MUSEUM360_DATA_PATH`; explicit load/start failure message without destroying data. |
| M7 | Medium | Browser smoke test excluded ninth page, no HTTP-level validation or full AI-contract test; desktop dependency undocumented. | Added HTTP/API tests; model-map/EXIF/size/corpus/low-confidence tests; extended real-browser test across nine pages and Arabic; optional dependencies documented. |
| M8 | Medium | Notebook's actual output path is `museum360_hieroglyph_v2`, README had outdated path, unclear runtime/Colab split. | Updated local and owner-handoff instructions, dependency files and precise artifact locations. All training notebooks left unchanged. |
| M9 | Medium | Persistence failure could return no usable response; non-atomic in-memory state despite file replace. | Catch save OSError at HTTP boundary; attempt reload of last saved data; explicit failure response if reload fails. This is not a transactional database. |
| L1 | Low | History serialization repeatedly inserted at front (quadratic). | Serialize then reverse once (linear). |
| L2 | Low | No explicit evaluation provenance or sample result distinction in active docs. | Status labels evaluation availability; demo examples and test logs explicitly distinguish QA fixtures vs actual results. |

Additional confirmed **remaining** limitations, tracked rather than invented:

| Priority | Open item | Impact / owner action |
|---|---|---|
| Critical (AI demo) | Genuine detection checkpoint + class map and permitted representative labeled images | Detection owner must provide compatible files and real test images; verify local inference on actual presentation machine. |
| High | Translation corpus absent; corpus generator includes both MuMMy train/test records | Team owner to export legitimate corpus with provenance; for evaluation use train-only retrieval and a separately held-out test split. Do not interpret exact test-corpus retrieval as generalization. |
| High | No verified real-image metrics | Detection evaluation doc explicitly says real dataset training/evaluation not run at the time of that report. No weight or new report supplied here. Translation branch reports historical experiments, but cannot reproduce them without data. |
| High | Live checkpoint/platform compatibility untested | Install requirements-ai and correct torch build on actual Windows/GPU/CPU machine. Check model task and embedded labels, latency and memory with real inputs before demo. |
| Medium | Reading direction/layout chosen manually; geometric grouping only | No automatic direction, validated quadrat reading model, damaged text handling or large-image tiling. Get expert feedback with a labeled corpus. |
| Medium | Language, provenance, dataset schema | Team corpus loader assumes MuMMy JSON exported from notebook, mixed English/German, no per-record source language or true dataset record identifier (generated IDs). Unsupported editorial/complex MdC sequences skipped, not silently flattened. No independent dataset/license verification. |
| Medium | Arabic only from pre-generated corpus, no live neural translation | NLLB translates modern-language corpus text, not hieroglyphs. Missing Arabic stays unavailable. Human review required. |
| Medium | ByT5 experiment not complete; standalone credibility helper uses fixed hand-set scores | No trained generative model or validated runtime confidence metric. The helper `translation/linguistic_check.py` and experimental notebooks are preserved but **not wired** into the demo; its fixed scores are not probabilities. |
| Medium | Single-user local persistence; no user accounts, role-based authorization, encrypted storage, backups, process-level file lock, production deployment | Run one instance per file, use synthetic visitor data, back up JSON, do not expose HTTP server to network. Corrupt file recovery requires user backup or new demo file. |
| Medium | Circular queue physical front/rear indices rebase on reload | Logical tour order persists and Undo restores logical state; physical slot snapshot not persisted. |
| Medium | Events are seeded, read-only planned activities; artifact images selected from bundled list | No event CRUD/admin UI or custom artifact photo upload was implemented or claimed. These are product extensions, not failed visible buttons. |
| Medium | Asset provenance and licenses | Generic demo records/illustrations, not authoritative museum catalog; fonts have included OFL notices. Image/dataset attribution and license compliance needs team review. |
| Low | Compatibility and accessibility breadth | Chromium desktop + 390px checked, not all browsers, real Windows, screen-reader workflows or performance under large data; legacy Qt layout not redesigned. |
| Low | Dependency advisories | Basic token-signature review and local hardening are done; no external CVE/SBOM scan or lockfile. Dependency ranges, optional platforms and exact checkpoint provenance remain risks. |

## 3. AI implementation audit

| Stage | Code / reality | Evidence or dependency |
|---|---|---|
| Upload | `POST /api/hieroglyph/analyze`, raw bytes, 12 MB cap | Real HTTP/browser upload plus invalid, empty and oversize requests tested. No weights are accepted via upload. |
| Processing | `image.open_image` enforces one supported image, 20 MP, upright EXIF, white transparent background; `detection.enhance` none/CLAHE/denoise/sharpen/combination | Unit tests use actual Pillow/OpenCV, including orientation and image size. Enhancements are options, not accuracy claims. |
| Detection | Ultralytics YOLO `best.pt`, `imgsz=960`, provisional threshold 0.25; class map checked against trusted embedded names | Missing model verified, output contract tested using fixed boxes and fake constructor. Genuine trained-model predictions not executed. |
| Boxes | Pixel coordinates in upright original image, detector confidence; optional JPEG preview, overlay and table | Browser tested synthetic boxes, cartouche click handling, selection. Low scores (<0.5) flagged; not calibrated. |
| Reading | `reading_order` groups overlapping boxes into rows/columns, uses chosen rtl/ltr, stacks top-to-bottom; cartouche is structural marker, not a sign | Unit tests and fixture order in both directions. Unknown/unsupported signs not promoted to verified text. Geometric heuristic, no learned sequence model. |
| Gardiner | Normalize case and numeric form; label suffix preserved, unknown/cartouche explicit | Class map must be contiguous and match checkpoint; fixture and schema tests. Corpus simple sign sequences only. |
| Text | Owner's `museum360.translation.TranslationEngine` uses whole-sign Levenshtein similarity `1 - edit_distance / max(sequence lengths)`. Threshold 0.6 only for nearby evidence, not answer fields. Require >=3 signs in web adapter. | Exact unambiguous match may retrieve transliteration/modern text; low-confidence exact, unknown, conflicting or near-only matches withhold translation. All `verified=false`. Legacy lookup remains only for compatibility/tests. |
| Arabic | Retrieved corpus field, machine translated offline by notebook (if supplied), rendered with `lang=ar dir=rtl` | Browser checked computed RTL and Arabic string. Synthetic QA fixture only; actual linguistic correctness not assessed. |

### Training / evaluation review

- Detection notebook uses Thoth-Sphinx dataset, real validation/test, synthetic option, YOLO train, metrics, confusion/threshold/enhancement analysis. Its own docs flag possible synthetic crop leakage from test photos and near-duplicate risks. Actual dataset/Drive files unavailable. Its standalone detection/reading snapshots were retained; local inference now has stricter validation and updated retrieval. Training still needs Colab/GPU, HF/Drive/internet.
- Notebook translation section uses MuMMy and NLLB modern-language → Arabic. It exports all records to corpus; held-out retrieval evaluation with that export would be contaminated. No live NLLB inference is invoked.
- Translation branch's historical `docs/evaluation.md` records Colab MuMMy and bbaw retrieval experiments, including low coverage, incorrect retrieved names/relations, mixed languages and split uncertainty. The team documented ByT5 work-in-progress. **Those reported values are not tests run in this audit** and should not be cited as new performance results. Preserve them for the team; rerun independently on proper splits before presenting accuracy.
- No model weights, datasets, corpus data, or notebooks were modified. The integration merge includes the translation branch's original code and reports, not a substitute for missing artifacts.

## 4. Installation and artifact locations

Use the root `README.md` Windows or macOS/Linux procedure. Standard-library base runtime:
`python main.py --data-file data/demo.json`. Port printed; default 8360, next 19 tried if occupied.
No secret env variable needed. `MUSEUM360_DATA_PATH` is an optional file location; no `.env` required.
Optional `requirements-ai.txt` pulls `requirements-image.txt` and Ultralytics/PyTorch;
`requirements-test.txt` installs image + browser QA; `requirements-desktop.txt` is legacy UI.
`requirements-translation.txt` is owner’s experiment dependency list, not runtime requirements.
Use a trusted, platform-compatible Torch build, pretrained checkpoint and matching labels; do not
download from an untrusted link. Git ignore protects local weights and save files.

| Exact location relative to repository root | Required for | Status in audited checkout |
|---|---|---|
| `models/hieroglyph/best.pt` | real detection | absent |
| `models/hieroglyph/class_map.json` | actual detection class-ID cross-check | absent |
| `models/hieroglyph/corpus.json` | transliteration/translation retrieval; optional Arabic | absent |
| `models/hieroglyph/metrics.json` | external evaluation metadata only | absent |
| `models/hieroglyph/.gitkeep` | directory tracked, not a model | present |
| `data/demo.json` (chosen runtime path) | local demo state | created automatically |

The notebook writes model exports to Google Drive `MyDrive/museum360_hieroglyph_v2/`.
Copy compatible files manually; the local application never references `/content` or Drive.
No internet needed after installing runtime packages and obtaining artifacts. Training, downloading
packages/datasets/checkpoints, and historical experiment notebooks require internet.

## 5. Test evidence

See `docs/qa/` for raw logs from executed commands. All fixtures use temporary data and never modify
team artifacts. A real Chromium binary (158.0.8127.0, obtained through a packaged browser because
Playwright CDN returned 403 in this environment) was used for browser QA.

| Executed check | Result |
|---|---|
| Original main baseline `python -m unittest discover -s tests -v` | 40 defined: 36 pass, 4 skipped (OpenCV then missing) |
| Final `python -m unittest discover -s tests -v` | 61 passing: custom DS, services, original translation tests, image and reading, config & HTTP tests |
| Clean venv standard-library startup + HTTP checks | Starts and seeds new JSON; root/JS/CSS/state/status HTTP 200, no AI package needed; 54 passing, 7 image-dependent tests intentionally skipped |
| `CHROMIUM_EXECUTABLE=/tmp/chromium python tools/web_smoke_test.py ...` | 20 browser management actions, undo restores domain structures, all nine pages, 390px overflow check, missing-model case, fixed-box fixture with Arabic RTL. No unexpected JS/console errors. |
| `QT_QPA_PLATFORM=offscreen python tools/ui_smoke_test.py ...` | 19 legacy Qt management actions, undo restores domain structures |
| `python demo_console.py`, syntax compile / Node JS syntax | CLI data-structure demo and parse checks |
| Real trained YOLO predictions, real corpus/Arabic output, Colab training, detection mAP/translation accuracy | **NOT run** — required weights, dataset, corpus unavailable. No claimed latency or accuracy. |

Tested environment: Linux, Python 3.12, Pillow 13.0.0, NumPy 2.3.5, OpenCV 4.14.0,
Chromium 158.0.8127.0, PySide6 6.12.1. Full Ultralytics/PyTorch runtime not installed
because no checkpoint is present; stand-ins exercise actual image/reading/retrieval contracts.
Basic signature scan of 17 fetched commits/113 distinct textual blobs before final integration
found no matches for common GitHub/AWS/API-key/private-key forms. This is not proof of absence,
and no production security or dependency-vulnerability certification is claimed. All literal asset
names checked existed; runtime browser assets loaded.

## 6. Presentation checklist

Management workflow is ready to rehearse. See `docs/demo/README.md` for step-by-step actions and synthetic QA inputs/outputs.
- [ ] Download/check out the audited branch, install Python, test on presentation machine.
- [ ] Start a NEW rehearsal save file (e.g. data/demo.json); back up actual data. Keep one instance running.
- [ ] Confirm nine navigation pages, dashboard charts, artifact create/move/search, gallery grid, storage.
- [ ] Register/admit visitor, rotate tour, demonstrate queue restoration, archive story, Undo.
- [ ] Restart once and verify data persists.
- [ ] Check browser zoom, screen/projector resolution and Arabic font rendering.
- [ ] Obtain `best.pt`, `class_map.json`, matching corpus and the owner's permitted test photos (AI gate).
- [ ] Install actual AI dependencies, check status and analyze one trusted real photo; ensure no weights/map mismatch, verify labels and box geometry.
- [ ] Rehearse row/column/direction manually, and compare output with expert reading; explain threshold, low confidence and unsupported signs.
- [ ] Demonstrate exact corpus retrieval and unmatched/uncertain case; Arabic is unreviewed machine output, never an independently verified ancient translation.
- [ ] Keep offline copy of model files, dependencies and inputs. If weights are still unavailable, demonstrate management and truthful missing-model page, not fictional predictions.
- [ ] Show test logs, distinguish synthetic QA fixture from actual inference and discuss limitations honestly.

**Release decision:** management demonstration passes local functional QA. Full AI release is held until
trusted external artifacts are delivered and genuine inference, held-out evaluation, Arabic review and machine-specific rehearsal pass.
