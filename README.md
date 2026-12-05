# ISGEC Overlay — MECH / STR Drawing Alignment & Mismatch Detection

**Standalone web application** that superimposes a **structural (STR)** general-arrangement drawing onto a **mechanical (MECH)** drawing of the same building, then reports item-level misalignments (bolts, clashes, offsets, and related issues).

Built as a browser UI on top of the ISGEC overlay pipeline (`core/`).

---

## Table of contents

1. [Project description](#1-project-description)
2. [Problem & proposed solution](#2-problem--proposed-solution)
3. [Methodology & project flow](#3-methodology--project-flow)
4. [Formulas & their purpose](#4-formulas--their-purpose)
5. [System architecture](#5-system-architecture)
6. [Features](#6-features)
7. [Dependencies](#7-dependencies)
8. [How to run](#8-how-to-run)
9. [Outputs](#9-outputs)
10. [Known limitations](#10-known-limitations)
11. [Development & tests](#11-development--tests)

---

## 1. Project description

Industrial plants are designed with separate CAD disciplines. The **mechanical GA** shows equipment, chutes, belts, and bought-out items. The **structural GA** shows beams, columns, plates, and bolt patterns. Both describe the same building, but they usually differ in:

- drawing units (mm vs m, or a wrong `$INSUNITS` header),
- coordinate origin and rotation,
- layer and block naming conventions.

Reviewers today overlay the drawings by hand in CAD and visually hunt for clashes and misaligned bolts. That is slow and easy to miss.

This project automates that review:

1. Align the STR drawing onto the MECH drawing using shared **grid labels** (for example `TP104-A`, `TP104-1`).
2. Produce one superimposed DXF with clear `MECH|…` / `STR|…` / `QA|…` layers.
3. Run geometry checks and export findings as JSON, CSV, DOCX, and on-drawing markers.

**Roles are never guessed from filenames.** The user labels each file as MECH or STR in the UI.

---

## 2. Problem & proposed solution

### Problem

| Challenge | Why it matters |
|---|---|
| Two drawings, different coordinate systems | Without a reliable transform, overlays are meaningless |
| Wrong or missing unit headers | Scale can be off by 1000× (m vs mm) |
| Dense industrial geometry | Manual review misses bolts off plates, steel through openings |
| Need for auditable results | Reviewers need IDs, magnitudes (mm), and downloadable reports |

### Proposed solution

1. **Grid-based registration** — Detect shared axis labels, form intersection correspondences, and fit a **similarity transform** (uniform scale + rotation + translation) with Umeyama and deterministic RANSAC.
2. **Human-in-the-loop axes step** — Pause so the user confirms grid prefix/axes and units when the header and grid disagree.
3. **Layered overlay** — Write `superimposed.dxf` with source-prefixed layers and a QA grid.
4. **Mismatch engine** — After alignment, compare MECH and STR features in millimetres (bolts, clash/opening fouls, edge offsets, width differences, etc.) and mark findings on QA layers (red = critical, orange = warning).

---

## 3. Methodology & project flow

### High-level flow

```text
Upload MECH + STR (.dxf / .dwg)
        │
        ▼
 Stages 1–6 (automatic)
   validate → inspect → convert → scan labels → clean policy → clean
        │
        ▼
 Stage 7 — confirm grid convention (+ units if needed)   ← user
        │
        ▼
 Stages 8–11 (automatic)
   fit → overlay → mismatch / spot-check / findings → package → done
        │
        ▼
 Downloads: superimposed DXF, previews, report, findings
```

### Pipeline stages

| # | Stage | What happens |
|---|---|---|
| 1 | Validate | Sniff format; refuse unreadable files |
| 2 | Inspect | Entity / layer counts |
| 3 | Convert | Normalise to DXF (DWG via ODA File Converter if installed) |
| 4 | Scan labels | Find grid texts present in both drawings |
| 5 | Clean policy | Derive what annotations to strip / keep |
| 6 | Clean | Write `cleaned/*_clean.dxf` (grid labels kept) |
| 7 | Grid axes | User picks prefix (e.g. `TP104-`) and axes (`A B C D 1 2 3`) |
| 8 | Fit | Shared intersections → similarity transform + quality gates |
| 9 | Overlay | Transform STR onto MECH; paint source layers + QA grid |
| 9.4 | Mismatch | Item-level MECH⇄STR checks |
| 9.5 | Spot-check | Intra-drawing support / clash warnings |
| 9.6 | Findings | Merge into `findings.json` / CSV / DOCX |
| 10 | Package | Preview PNGs + `report.json` |
| 11 | Done | Download links in the UI |

Typical runtime on TP-104-scale drawings: about **30–75 seconds** after axes are confirmed (longer machines or cold starts may take more).

### Project directories (conceptual)

```text
uploads/     → raw files as uploaded
converted/   → normalised DXF
cleaned/     → annotations stripped, grid kept
axes/        → confirmed convention + units sidecars
out/         → superimposed.dxf, previews, findings, report
stages/      → per-stage JSON (audit, mismatch, …)
```

---

## 4. Formulas & their purpose

Alignment uses **x, y coordinates** of shared grid corners. Names like `TP104-A` only identify which corner on MECH matches which corner on STR.

### 4.1 Grid intersection

Each axis is a line (point + direction). Corner `A-1` is the intersection of lines `A` and `1`:

\[
\text{den} = d_{Ax}\,d_{1y} - d_{Ay}\,d_{1x},\quad
t = \frac{(x_1-x_A)\,d_{1y}-(y_1-y_A)\,d_{1x}}{\text{den}}
\]

\[
(x,y)_{A\text{-}1} = (x_A,y_A) + t\,(d_{Ax},d_{Ay})
\]

**Purpose:** Build the same named corners in both drawings so they can be paired.

### 4.2 Similarity transform (alignment model)

Map a structural point \((x_s,y_s)\) into mechanical coordinates:

\[
\begin{bmatrix} x' \\ y' \end{bmatrix}
=
s
\begin{bmatrix}
\cos\theta & -\sin\theta \\
\sin\theta & \cos\theta
\end{bmatrix}
\begin{bmatrix} x_s \\ y_s \end{bmatrix}
+
\begin{bmatrix} t_x \\ t_y \end{bmatrix}
\]

Equivalently: \(x' = a x_s + b y_s + t_x\), \(y' = c x_s + d y_s + t_y\).

**Purpose:** One uniform scale, one rotation, one shift — what two drawings of the same building should share (no shear).

### 4.3 Umeyama closed-form fit

From paired corners \(p_i\) (STR) and \(q_i\) (MECH):

1. Centres \(\mu_p\), \(\mu_q\)
2. Covariance of the centred clouds → SVD → rotation \(R\) (mirror blocked by default)
3. Scale \(s\) from singular values / STR variance
4. Translation \(t = \mu_q - s R \mu_p\)

**Purpose:** Best least-squares similarity from the correspondences.

### 4.4 Residual & RMS

\[
r_i = \sqrt{(x'_i - x_{m,i})^2 + (y'_i - y_{m,i})^2},\qquad
\text{RMS} = \sqrt{\overline{r_i^2}}
\]

**Purpose:** Measure how far each corner lands after the transform.

### 4.5 Deterministic RANSAC

Inlier radius:

\[
\tau = 0.002 \times \text{(median MECH grid spacing)}
\]

Every pair of correspondences is tried as a minimal similarity; the hypothesis with the most inliers (then best inlier RMS) wins and is refit with Umeyama.

**Purpose:** Reject mis-paired or noisy grid labels without random sampling.

### 4.6 Leave-one-out (stability)

Drop each inlier in turn, refit, measure that point’s residual. Require:

\[
r_{\text{loo}} \le 0.005 \times \text{(median MECH grid spacing)}
\]

**Purpose:** Refuse a fit that depends on a single bad correspondence.

### 4.7 Units / scale prior

\[
s_{\text{expected}} = \text{MECH units per STR unit from chosen / header units}
\]

\[
s_{\text{grid}} = \frac{\text{median MECH grid spacing}}{\text{median STR grid spacing}}
\]

Gate: \(|s / s_{\text{expected}} - 1| \le 0.02\). If header and grid disagree, the job pauses for a manual unit choice.

**Purpose:** Catch m↔mm mistakes before overlay.

### 4.8 After alignment — mismatch distances

Once STR is in MECH space, checks report millimetre gaps (examples):

| Check | Idea | Typical thresholds (TP-104) |
|---|---|---|
| Bolt ↔ hole | Centre distance | Search up to ~150 mm; report if \(> \approx 0.5\)–\(2\) mm |
| Edge offset | Parallel MECH/STR edges | Search 25 mm; OK if \(\le 5\) mm; needs \(\ge 300\) mm overlap |
| Clash / opening | Steel through chute, etc. | Geometry overlap length reported in mm |
| Width difference | Opposite equal edge shifts | Reported when width differs beyond tolerance |

**Purpose:** Separate “drawings lined up” from “items on the drawings disagree.”

---

## 5. System architecture

```text
┌─────────────────────────────────────────────────────────┐
│  Browser                                                │
│  static/index.html + app.js + styles.css                │
│  (upload UI, stage rail, axes form, findings table)     │
└──────────────────────────┬──────────────────────────────┘
                           │ HTTP JSON / multipart
                           ▼
┌─────────────────────────────────────────────────────────┐
│  FastAPI (app.py)                                       │
│  ├── routers/api.py   — REST API + background workers   │
│  ├── pipelines.py     — stage driver                    │
│  └── jobs.py          — job state on disk under jobs/   │
└──────────────────────────┬──────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────┐
│  core/  (one module per stage + geometry kernel)        │
│  ├── validate, inspect, convert, labels, clean_*        │
│  ├── grid, axes, units, fit                             │
│  ├── transform2d (Umeyama, RANSAC, LOO)                 │
│  ├── overlay, package                                   │
│  └── mismatch/ (bolts, clash, offset, …) + findings     │
│  profiles/tp104.json — drawing-family rules             │
└─────────────────────────────────────────────────────────┘
```

| Layer | Responsibility |
|---|---|
| UI | Upload, poll status every ~500 ms, confirm axes, show findings |
| API | Job creation, validation, downloads |
| Pipeline | Ordered stages; pauses at axes |
| Core geometry | Fit + mismatch math (no HTTP knowledge) |
| Profiles | Per-project block/layer families (e.g. TP-104) |

---

## 6. Features

- 2-file and multi-file (MECH × STR pairs) upload
- Explicit MECH / STR roles
- DWG→DXF when ODA File Converter is available; DXF always works
- Grid convention confirmation + unit override
- Similarity fit with quality gates (forceable except “too few points”)
- Superimposed DXF with `MECH|`, `STR|`, `QA|` layers
- Mismatch findings with severity colours (red critical, orange warning)
- Previews, `report.json`, findings JSON / CSV / DOCX
- Optional annotated DXF and DWG export (ODA required for DWG)

---

## 7. Dependencies

### Python packages (`requirements.txt`)

| Package | Role |
|---|---|
| `fastapi` | Web API |
| `uvicorn[standard]` | ASGI server |
| `ezdxf` | Read / write / transform DXF |
| `matplotlib` | Preview PNGs |
| `python-multipart` | File uploads |
| `python-docx` | Findings DOCX export |

Dev / tests extras: see `requirements-dev.txt` (e.g. `pytest`, `requests`).

### System

- **Python 3.10+** recommended (developed with 3.12)
- **ODA File Converter** — only required for `.dwg` import/export  
  Without it, use `.dxf` inputs

---

## 8. How to run

### Windows (PowerShell)

```powershell
cd <this-repo>
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000 --reload
```

Open **http://127.0.0.1:8000**

### Linux / macOS

```bash
cd <this-repo>
pip install -r requirements.txt
./run.sh                    # http://localhost:8000
# PORT=8765 ./run.sh        # alternate port
```

### Using the app

1. Drop **MECH drawing** and **STR drawing** (`.dxf` preferred).
2. Click **Start Overlay**; wait through stages 1–6.
3. At **Grid axes**, pick or type prefix + axes (e.g. `TP104-` and `A B C D 1 2 3`).
4. If asked, set units (`mm` / `m` / …) — drawings themselves are never modified.
5. Confirm and wait for Fit → Overlay → Findings.
6. Download superimposed DXF, previews, and findings from the Done / Depth analysis panels.

### Tests

```bash
python -m pytest -q
python tests/verify_fixes.py    # recorded fix reproductions
```

Live smoke test (needs TP-104 DXFs + running server): see `tests/smoke_test.py`.

---

## 9. Outputs

Per job under `jobs/<job_id>/`:

| Artifact | Meaning |
|---|---|
| `out/superimposed.dxf` | Aligned MECH + STR + QA markers |
| `out/preview.png` / `preview_grid.png` | Full and grid close-up images |
| `out/report.json` | Audit trail, fit quality, mismatch summary |
| `out/findings.{json,csv,docx}` | Item-level findings |
| `transform.json` | Scale, rotation, residuals, correspondences |
| `grid_mech.json` / `grid_str.json` | Detected axes |

QA severity colours in the DXF:

| Layer | Colour | Meaning |
|---|---|---|
| `QA\|MISMATCH_CRITICAL` | Red (ACI 1) | Critical |
| `QA\|MISMATCH_WARNING` | Orange (ACI 30) | Warning |
| `QA\|MISMATCH_INFO` | Grey (ACI 8) | Info / review |

---

## 10. Known limitations

- **No authentication** — do not expose on a public network.
- **DWG needs ODA**; DXF does not.
- **Grid convention is user-supplied** — the app suggests, you confirm.
- **Closing the browser does not stop the worker** — output remains under `jobs/`.
- **`--reload` can kill an in-flight job** if source files change mid-run; re-upload if Fit appears stuck with no `transform.json`.
- **Mismatch coverage depends on profiles/rules** — “no finding” can mean “not compared,” not “perfect.” Edge offset search is capped (e.g. 25 mm) and needs long parallel overlap.
- Affine fit is **diagnostic only** (allows shear).

Further mismatch notes: `DETECTION_IMPROVEMENTS.md`, `training_data/README.md`. Historical fix log: `FIXES.md`.

---

## 11. Development & tests

```bash
python -m uvicorn app:app --host 127.0.0.1 --port 8000 --reload
python -m pytest -q
python -m pytest -q -m "not slow"
```

Synthetic MECH/STR pairs with known transforms: `tests/synth.py`.  
Runtime data under `jobs/` is gitignored.

---

## License

Same terms as the underlying ISGEC pipeline scripts this application grew out of.
