# Synthetic GA training dataset

This folder contains **100 paired, vector CAD examples** generated for development of the MECH↔STR mismatch detector.

## Dataset contents

`ga_pairs/GA-0001/` through `ga_pairs/GA-0100/` each contain:

- `MECH.dxf` — mechanical GA drawing
- `STR.dxf` — matching structural GA drawing
- `annotation.json` — ground-truth pair label, planted defect, target entity handles, dimensions and grid metadata

The root of `ga_pairs/` contains:

- `manifest.csv` — one row per pair, including split and label
- `dataset_summary.json` — counts by split and defect family

All drawings are DXF R2018, in millimetres, and authored in a shared coordinate frame. They include grid lines, structural beams and columns, equipment footprints, supports, chute openings, plates and bolt/hole patterns.

## Labels

Ten balanced categories are included, with ten pairs each:

| Label | Meaning |
|---|---|
| `clean` | Correctly aligned reference pair |
| `equipment_shift` | Mechanical equipment shifted relative to its supports |
| `equipment_rotation` | Mechanical equipment rotated relative to the structural frame |
| `beam_shift` | Structural beam shifted away from the intended support line |
| `opening_fouling` | Structural beam deliberately passes through a mechanical opening |
| `column_clash` | Structural column placed inside an equipment footprint |
| `bolt_pattern_offset` | Mechanical bolt pattern shifted relative to structural holes |
| `support_pad_offset` | One mechanical support pad moved off the beam centreline |
| `missing_beam` | Structural support beam removed |
| `plate_offset` | Structural connection plate and its hole pattern shifted |

Each annotation includes `expected`, `severity`, `expected_finding_kind`, `target_entity_handles`, and the exact planted displacement or rotation where applicable.

## Train / validation / test

The default 100-pair generation is stratified by defect family:

- Train: 60 pairs
- Validation: 20 pairs
- Test: 20 pairs

Every split contains all ten categories. The split is deterministic for a given seed.

## Regenerate

From the project root:

```bash
python tools/generate_ga_training_set.py --out training_data/ga_pairs --pairs 100 --seed 1042026
```

Use a different seed and a different output directory to create another independent synthetic batch.

## Important limitations

These are **synthetic CAD examples**, not approved engineering drawings and not a substitute for real labelled project data. They are useful for pipeline testing, pretraining, augmentation and regression tests. A production model must also be trained and evaluated on real MECH/STR GA pairs from multiple projects, CAD exporters, layer conventions, scales, units and drawing styles.

The current detector is geometry/rule based. Generating this dataset does not itself train an ML model. The annotation files provide supervised labels for a separate ML training pipeline. Keep train/validation/test splits grouped by real project when adding real data to avoid leakage between nearly identical drawing revisions.
