# Paper figure pack — captions & provenance

Source job: `jobs/790ab691093f` (TP-104 MECH GA × TP-104 STR GA).
All “system” figures are taken from that job’s real outputs (not AI drawings).

## Fig. 1 — `fig1_architecture.png` (full page width, landscape)
**Caption.** System architecture of the MECH/STR overlay service: the browser
uploads drawings and confirms grid/units; a FastAPI server dispatches Python
worker threads through validate/convert, cleaning, grid extraction, similarity
fit, overlay build, mismatch rules/spot-checks, and packaging; job state is
stored on disk; outputs include the overlay DXF, previews, findings
(JSON/CSV/DOCX), and the audit report.

## Fig. 3 — `fig2_grid_recovery.png` (one column)
**Caption.** Recovered TP-104 building grid in plan view from the MECH drawing
(`grid_mech.json`): dash-dot axes TP104-A…D and TP104-1…3 with intersections
shown as filled points (A/1 annotated).

## Fig. 4 — `fig3_registration.png` (one column)
**Caption.** Grid registration using the 12 real MECH↔STR correspondences
stored in `transform.json`. Left: MECH (blue) and STR (orange) intersection
sets before alignment (centroid-centred; STR offset for display only). Right:
after the similarity transform \(s, R(\theta), t\) the mapped STR points
coincide with MECH. Fit for this job: \(s \approx 1\), \(\theta \approx 0\),
12/12 inliers.

## Fig. 5 — `fig4_overlay.png`
**Caption.** Superimposed TP-104 overlay produced by the system
(`out/preview_grid.png`): MECH and STR geometry in a shared frame with
recovered grid labels visible. *Direct system output — do not replace with a
mock screenshot.*

## Fig. 7 — `fig5_findings.png`
**Caption.** Findings view for the same job: a crop of `preview.png` with the
selected clash located, and a table of real mismatches (IDs, kind, severity,
magnitude in mm, message) taken from `out/findings.json`. Includes
MM-0024 (CLASH, ≈1389 mm through chute opening 13B18A).

## Fig. 8 — `fig6_perturbation.png`
**Caption.** Three local views of the chute-penetration case on TP-104:
(a) MECH chute opening; (b) structural member occupying the opening after
registration; (c) system flag MM-0024 CLASH with measured penetration
≈1389 mm. Geometry from the job’s cleaned DXFs / `out/superimposed.dxf`.

## Files checklist
| Paper fig | File | Origin |
|-----------|------|--------|
| Fig. 1 | fig1_architecture.png | Drawn schematic |
| Fig. 3 | fig2_grid_recovery.png | Real `grid_mech.json` |
| Fig. 4 | fig3_registration.png | Real `transform.json` points |
| Fig. 5 | fig4_overlay.png | Real `preview_grid.png` |
| Fig. 7 | fig5_findings.png | Real findings + preview |
| Fig. 8 | fig6_perturbation.png | Real DXF crops + MM-0024 |
