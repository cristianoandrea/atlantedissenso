# Atlante del Dissenso — Scuola del Dissenso

**Atlante delle pratiche performative del dissenso** (*Atlas of performative practices of dissent*).

An open, bilingual (IT / EN) digital atlas and archival platform exploring how protest movements from the mid-19th century to the present have organized bodies, images, symbols, and spatial devices into shared performative languages — drawing on Charles Tilly's notion of *repertoires of contention*.

## Overview

The platform combines a **zero-dependency static web application** (`index.html`, `web/`) with a **Python 3 data pipeline** (`src/data_pipeline/`) that converts the curatorial spreadsheet (`PERFORMING DISSENT.xlsx`) into a normalized CSV catalog and local image archive.

### Thematic Pathways (*Percorsi*)

| # | Percorso | Nucleus (IT / EN) | Status | Episodes |
| --- | --- | --- | --- | --- |
| 01 | **DIE-IN** | Coreografia e corpo / Choreography and body | Active | 45 |
| 02 | **TRAVESTIMENTO** | Maschera e carnevale / Mask and carnival | Active | 59 |
| 03 | **SOTTRAZIONE** | Sottrazione e visibilità / Subtraction and visibility | Upcoming | — |
| 04 | **BARRICATA** | Infrastruttura e spazio urbano / Infrastructure and urban space | Upcoming | — |

*(104 documented episodes and 60 archival images currently published.)*

## Running the Web App Locally

The frontend uses native ES modules and fetches `data/performances.csv` at runtime, so it should be served via a local HTTP server (rather than opened directly via `file://`). No build step or Node.js dependencies are required.

```bash
python3 -m http.server 8000
```

Then open [http://localhost:8000](http://localhost:8000) in your browser.

### Key Frontend Features

- **Bilingual UI (ITA / ENG)** toggle across landing page, pathways, and episode cards
- **Hash-based client-side routing** (`#/` and `#/percorso/<slug>`), compatible out of the box with static hosting and GitHub Pages
- **Dual exploration views** per pathway: *Iconography* visual grid and *Complete Index* table
- **Episode detail modal** with archival image, normalized dates, historical context, external sources, and keyboard/button navigation
- **Curatorial sections** for selected critical texts, public program notes, speakers, and toolkits

## Repository Structure

```text
atlantedissenso/
├── index.html                         # Entry point for the static web app
├── PERFORMING DISSENT.xlsx            # Curatorial source spreadsheet (read-only input)
├── presentazione_progetto.key         # Project presentation
├── web/
│   ├── css/
│   │   └── styles.css                 # Layout, typography, and responsive styles
│   ├── js/
│   │   ├── app.js                     # Application state, routing, and event handling
│   │   ├── csv.js                     # RFC-4180 CSV parser and data loader
│   │   ├── percorsi.js                # Curatorial definitions, team metadata, and IT/EN UI copy
│   │   └── views/
│   │       ├── landing.js             # Landing page view
│   │       └── percorso.js            # Pathway view and episode modal
│   └── assets/
│       └── covers/                    # Cover imagery for upcoming pathways
├── data/
│   ├── performances.csv               # Unified, normalized performance catalog
│   └── images/
│       ├── die-in/                    # Extracted archival images for DIE-IN
│       └── travestimento/             # Extracted archival images for TRAVESTIMENTO
├── src/
│   └── data_pipeline/
│       ├── date_utils.py              # ISO-8601 date parsing, validation, and IT/EN formatting
│       ├── xlsx_to_csv.py             # Converts the Excel workbook to CSV + images (stdlib only)
│       └── validate_data.py           # Verifies CSV schema, ISO dates, and image integrity
└── tests/
    └── test_date_utils.py             # Unit tests for date normalization and formatting
```

## Data Pipeline

All pipeline scripts rely solely on the **Python 3 standard library** (no third-party packages required).

### Regenerate CSV & Images from Excel

Run from the repository root whenever `PERFORMING DISSENT.xlsx` is updated (including when new rows or new category worksheets are added):

```bash
python3 -m src.data_pipeline.xlsx_to_csv
```

Optional flags:

- `--input <path>` — source `.xlsx` file (default: `PERFORMING DISSENT.xlsx`)
- `--output <path>` — destination CSV file (default: `data/performances.csv`)
- `--images-dir <path>` — destination images root directory (default: `data/images`)
- `--no-clean` — keep existing files in category image folders instead of refreshing them

### Validate Data & Run Tests

```bash
python3 -m src.data_pipeline.validate_data
python3 -m unittest discover -s tests -v
```

Validation checks header schema, unique IDs, strict ISO-8601 date validity (`date_start <= date_end`), non-empty image files on disk for every `image_path`, and verifies that no orphaned images exist in `data/images/`.

## CSV Schema (`data/performances.csv`)

| Column | Description |
| --- | --- |
| `id` | Stable unique identifier (`<category>-<NNN>`, e.g. `travestimento-001`, `die-in-001`) |
| `category` | Normalized category slug derived from the worksheet name (`travestimento`, `die-in`) |
| `category_label` | Original worksheet name (`TRAVESTIMENTO`, `DIE-IN`) |
| `source_num` | Original `NUM` value where present |
| `subcategory` | Original `Sub cat` value or curatorial notes |
| `event` | Episode / performance title (`Evento`) |
| `date_start` | Uniform ISO-8601 start date (`YYYY-MM-DD`, `YYYY-MM`, or `YYYY`), empty only for approximate periods |
| `date_end` | Uniform ISO-8601 end date (`YYYY-MM-DD`, `YYYY-MM`, or `YYYY`) for ranges |
| `date_note` | Editorial or approximate date qualifier when present (e.g. `data da verificare`, `fine 800 inizio 900`) |
| `year` | Extracted 4-digit start year for sorting and filtering |
| `location` | Place (`Luogo`) |
| `context` | Historical and performative context (`Contesto`) |
| `image_path` | Relative path to the local extracted image (e.g. `data/images/die-in/...`), or empty if none |
| `image_caption` | Caption or reference note associated with the image |
| `image_source_url` | External hyperlink attached to the image/caption cell |
| `online_sources` | `Fonti Online` with Excel cell hyperlinks resolved |
| `publications` | `Pubblicazioni` with Excel cell hyperlinks resolved |
| `archives` | `Archivi` with Excel cell hyperlinks resolved |

## Deployment (GitHub Pages)

Because the site is completely static and uses hash routing:

1. Push the repository to GitHub.
2. Go to **Settings → Pages**.
3. Under **Build and deployment**, select **Deploy from a branch**, choose `main` and `/ (root)`, and save.

## Team

- **Elena di Battista**
- **Andrea Cristiano**
