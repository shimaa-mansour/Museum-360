# MUSEUM 360 – Smart Museum Management System

A browser-based system for managing an Egyptian heritage museum, built for the **CSC313 Data Structures**
course at Delta University. Every data structure is implemented from scratch and drives a real feature:
artifacts, galleries, visitors, restoration, storage, a Time Capsule archive, and an activity history with Undo.

The project also includes an experimental **Hieroglyph AI** page that detects hieroglyphic signs in an image,
orders them and looks up their transliteration and translation.

![Dashboard](docs/screenshots/dashboard.jpg)

## Features

| Module | What it does | Data structure |
|---|---|---|
| Dashboard | Collection, storage, restoration and visitor overview | reads all structures |
| Artifacts | Add, edit, delete, search and move artifacts | Singly Linked List |
| Galleries & Exhibitions | Halls with a floor plan of showcases; no two artifacts in one spot | Array + 2D Array |
| Visitors | Entry line, admitted log, weekly trend | Queue, Linked List, Array |
| Guided Tours | Repeating daily tour schedule | Circular Queue |
| Restoration | Pending, in-progress and completed requests | Queue + Linked Lists |
| Storage | Fixed number of shelves, free and used slots | Array |
| Time Capsule | Historical stories linked to artifacts | Linked List |
| Activity History | Every action recorded; Undo reverses the latest one | Stack |
| Hieroglyph AI *(experimental)* | Sign detection, reading order, transliteration and translation lookup | – |

| | |
|---|---|
| ![Artifacts](docs/screenshots/artifacts.jpg) | ![Galleries](docs/screenshots/galleries.jpg) |
| ![Visitors](docs/screenshots/visitors.jpg) | ![Hieroglyph AI](docs/screenshots/hieroglyph-ai.jpg) |

## Data structures

All structures live in [`museum360/data_structures/`](museum360/data_structures) and are written without
Python's built-in collections. Arrays and queues use fixed-size memory blocks allocated once.

| Structure | File | Used for | Why |
|---|---|---|---|
| Array (`StaticArray`) | `static_array.py` | Gallery halls, storage shelves, weekly visitor counters | Fixed number of halls and shelves; O(1) access by index |
| 2D Array (`Grid2D`) | `grid_2d.py` | Showcase positions inside each hall | One cell per showcase, so two artifacts can never share a spot; O(1) access by (row, col) |
| Singly Linked List | `linked_list.py` | Artifact collection, admitted visitors, restoration records, stories | Size changes constantly; O(1) append with a tail pointer, no shifting on delete |
| Queue (linked) | `linked_queue.py` | Visitor entry line, restoration requests | First come, first served; O(1) enqueue and dequeue |
| Circular Queue | `circular_queue.py` | Guided-tour schedule | Tours repeat; `rotate()` reuses the fixed array with modulo wrap-around |
| Stack (linked) | `linked_stack.py` | Activity History and Undo | The last action is the first one undone (LIFO) |

### How Undo works

Every operation pushes an `Action` onto the history stack with exactly what is needed to reverse it.
`MuseumSystem.undo()` pops the newest action and sends it back to the module that created it.

| Operation | Stored in the action | Undo |
|---|---|---|
| Add artifact | its id | remove it from the list and free its shelf |
| Delete artifact | the artifact and its position | `insert_at(position)` and re-occupy its shelf |
| Update artifact | the old values | restore the old values |
| Move artifact | the old location | move it back |
| Register visitor | – | `remove_last()` from the queue |
| Admit visitor | visitor id | remove from the admitted list, `enqueue_front()` |
| Start restoration | request id | return it to the front of the pending queue |
| Run next tour | – | reverse rotate: `enqueue_front(remove_last())` |

## Getting started

Requires **Python 3.10+** and a modern browser. The museum system uses the standard library only.

```bash
git clone https://github.com/MennatullahMourad/MUSEUM-360.git
cd MUSEUM-360
python main.py --data-file data/demo.json
```

The app opens at `http://127.0.0.1:8360/`. Options: `--port` to choose the port, `--no-browser` to skip
opening the browser, `--data-file` to choose the save file. Stop the server with `Ctrl+C`.

Data is saved automatically to a local JSON file after every operation (written to a temporary file first,
then swapped in). `Ctrl+Z` or the **Undo** button reverses the latest operation.

### Tests

```bash
python -m unittest discover -s tests -v
python demo_console.py        # console demo of each data structure
```

## Project structure

```
MUSEUM-360/
├── main.py                    # starts the local server and opens the browser
├── museum360/
│   ├── data_structures/       # array, 2D array, linked list, queues, stack
│   ├── models.py              # Artifact, Visitor, Gallery, ...
│   ├── services/              # one manager per module + MuseumSystem (undo, saving)
│   ├── web/                   # local HTTP API + HTML/CSS/JS interface
│   ├── hieroglyph/            # experimental: image processing, detection, reading order
│   ├── translation/           # experimental: corpus lookup engine
│   └── ui/                    # earlier desktop prototype (not used by main.py)
├── assets/                    # images and fonts served locally
├── notebooks/                 # Colab notebooks for model training and translation experiments
├── tests/                     # unittest suite
├── tools/                     # browser smoke tests and evaluation scripts
└── docs/                      # module notes and screenshots
```

### How the interface talks to the data structures

| Request | What happens |
|---|---|
| `GET /api/state` | reads every structure into JSON for the page |
| `POST /api/action` `{"op": "visitor.admit"}` | calls the matching service method, e.g. `VisitorManager.admit_next()` (dequeue) |
| `GET /api/search?kind=artifacts&q=…` | linear search on the artifact linked list |

## Hieroglyph AI (experimental)

The last page of the app is an extra built on top of the museum system:

```
Image → preprocessing → sign detection (YOLO) → reading order → Gardiner sequence → transliteration → English + Arabic
```

| | |
|---|---|
| ![Life and power](docs/screenshots/inscription-life-and-power.jpg) | ![A wish for life](docs/screenshots/inscription-wish-for-life.jpg) |

- **Detection & image processing:** YOLO model trained on the Thoth-Sphinx dataset; CLAHE, denoising and
  sharpening; boxes with confidence and Gardiner codes.
- **Reading order:** geometric ordering for right-to-left, left-to-right, rows, columns and stacked signs.
- **Translation lookup:** sequences are matched against a corpus built from the MuMMy dataset, with English,
  Arabic and transliteration.
- **Image library:** 15 rendered sample inscriptions on papyrus, stone and painted walls.
- **Gardiner lookup:** enter codes manually to find a text.

**Limitations.** Translation is a corpus lookup, not a general translator: an inscription is translated only
if its sign sequence exists in the corpus. Detection can miss or confuse visually similar signs. Arabic text is
machine translation and is labeled as such in the interface.

**Running it.** Install `requirements-ai.txt` and place the model files in `models/hieroglyph/`
(`best.pt`, `class_map.json`, `corpus.json`). They are not included in this repository. Without them, the
museum system works normally and **Try sample boxes** demonstrates reading order.
Module notes: [detection](docs/detection/README.md) · [translation](docs/translation.md) · [datasets](docs/datasets.md).

## Team

| Member |
|---|
| Mennatullah Mourad |
| Shimaa Mansour |
| Mariam Ahmed |

## Credits

- Datasets: Thoth-Sphinx (CC BY-NC 4.0), MuMMy (CC BY-SA 4.0). Arabic translations prepared with NLLB-200 (CC BY-NC 4.0).
- Detection framework: Ultralytics YOLO (AGPL-3.0).
- Fonts: Cinzel, Manrope, Noto Sans Arabic, Noto Sans Egyptian Hieroglyphs (SIL Open Font License, see `assets/fonts/`).
- Illustrations and artifact images were created for this project and are not photographs of real museum objects.

Academic project, CSC313 Data Structures, Delta University, 2026.
