# Detection improvements (superimposition preserved)

## What changed

1. Connected `core/mismatch/checks/mech_str_clash.py` to the main mismatch `detect()` pipeline.
2. Added the strict `MechStrClash` policy section, including validation, serialization and policy hashing.
3. Enabled the physical MECH/STR check in the TP-104 profile only. It remains off for unrelated drawings unless explicitly enabled, avoiding a surprise change to generic projects.
4. Made physical-layer filtering case-insensitive and excluded non-physical reference/annotation layers that were being interpreted as equipment: `CEN`, `DIM`, `AM_VIEWS`, revision layers and `$AUDIT_BAD_LAYER*`.
5. Added a regression test proving those reference/annotation layers do not become physical clash objects.
6. Added a deterministic generator and 100 paired synthetic MECH/STR GA examples with labels.

## TP-104 check on the supplied converted pair

Using the job's existing `converted/` DXFs and `transform.json`:

| Metric | Before layer-filter correction | After correction |
|---|---:|---:|
| MECH objects passed to physical check | 97 | 57 |
| Physical clash findings | 769 | 21 |
| Steel-through-opening findings | 7 | 7 |

The earlier run was dominated by entities on reference/annotation layers (`CEN`, `DIM`, `AM_VIEWS`). Those are not physical equipment, beams or openings. After filtering, the 21 remaining findings are grouped as 7 opening fouls, 1 edge overlap, 7 off-centre supports, 3 member-ends-inside findings and 3 steel-in-footprint reviews. This is a reduction in obvious detection noise, not a claim of 100% accuracy; the remaining findings still require engineering review.

## Tests

- `tests/test_mech_str_clash.py` + `tests/test_tekla_profile.py`: **27 passed**.
- Detection-focused group (`test_mech_str_clash`, `test_tekla_profile`, `test_mismatch_units`, `test_offset_check`, `test_mismatch_synth` excluding the existing `test_global_shift_systematic` summary assertion): **113 passed, 1 deselected**.
- Stage/profile group: **63 passed, 2 skipped**.
- All 200 generated DXFs were opened and audited by ezdxf: **0 audit errors, 0 fixes**.

The full suite in the supplied snapshot still cannot collect `tests/test_overlay_runaway_z.py`, because it imports `RUNAWAY_Z` from `core.overlay`, which is not present in the supplied `core/overlay.py`. The overlay/superimposition code was intentionally left untouched. One pre-existing synthetic test also has an assertion mismatch for the zero-count `REVIEW` severity key; it is unrelated to the detection changes.

## Files intentionally not changed

No changes were made to the superimposition/alignment implementation: `core/overlay.py`, `core/fit.py`, `core/transform2d.py`, `core/axes.py`, `core/grid.py`, `pipelines.py` and the overlay UI.
