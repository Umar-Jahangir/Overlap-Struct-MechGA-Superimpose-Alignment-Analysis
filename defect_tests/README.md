# TP-104 defect tests

Each file is a copy of one TP-104 drawing with **one** planted misalignment.
Run it through the app paired with the *other* drawing unchanged:

* `MECH_*.dxf` → upload as the **MECH drawing**, with your original `TP-104 STR GA (1).dxf` as STR
* `STR_*.dxf`  → upload as the **STR drawing**, with your original `TP-104 MECH GA (1).dxf` as MECH

The correct pair (no defect) gives **7 critical, 2 warnings, 6 to review**:
the 7 critical are real — STR members running through the chute opening
13B18A in bays B-C / 1-2 and 2-3.  Anything beyond that comes from the defect.

| File | Defect | Expected result |
|---|---|---|
| MECH_RTR_pulley_moved__300_mm_X… | RTR pulley 1ADB5E moved +300 mm X (your "Defected" file) | drum overlaps beam 12FE by 32 mm; beam 12A9 stops 179 mm inside RTR; a pad overhangs beam 124F |
| MECH_RTR_pulley_moved__250_mm_Y | RTR moved -250 mm Y | a bearing pad 100 mm off the centre of beam 118F |
| MECH_RTR_pulley_rotated_3_degrees | RTR turned 3° | pads 78–126 mm off the beam centrelines |
| MECH_RTR_pulley_moved_only_20_mm_X | RTR moved 20 mm X | both pads 20 mm off the beam centrelines (WARNING) |
| MECH_Conveyor_drive_moved__200_mm_X | drive 2A8B20 moved +200 mm X | pads 336 mm off beam centres; the two "beam ends inside" warnings change |
| MECH_Chute_moved__400_mm_Y | chute moved +400 mm Y | 16 new/changed CRITICAL "steel through an opening" |
| MECH_Motor__bought_out__moved_1_5_m… | motor 22FFAC moved into the building | 2 beams stop inside it; a 250 mm plate inside its outline |
| MECH_Motor_moved_300_mm_where_there_is_no_steel | motor 13A0FD moved 300 mm, nothing near it | **nothing** — correct: it touches no steel before or after |
| STR_STR_beam_12FE_moved__150_mm_X… | beam under the pulley moved -150 mm | RTR pad 150 mm off the beam centre |
| STR_STR_beam_124F_moved__400_mm_X… | beam moved under the pulley's bearing | RTR pad 97 mm off the beam centre |
| STR_STR_bracing_member_copied_into_the_chute | extra member in the chute | 1 more CRITICAL in the chute |
| STR_STR_column_copied_onto_the_conveyor_drive | a 300 mm column placed in the drive | "plate inside the outline" (review) |

`results.json` is the machine-readable result of `tools/defect_bench.py`.
Re-run the whole set with:

```
python tools/defect_bench.py "TP-104 MECH GA (1).dxf" "TP-104 STR GA (1).dxf"
```

## Several defects in one pair (`combined/`)

Each folder holds a defected **MECH.dxf + STR.dxf pair** (upload them together)
and `defects.txt` listing what was planted.  Every finding that is new is
traced back to the defect whose item it involves; anything that traces back
to no defect would be noise the combination created.

| Folder | Defects planted | Detected | Unexplained findings |
|---|---|---|---|
| MECH_only__4_items_moved | pulley +20 mm, drive +200 mm, chute +400 mm, motor into building | 4 / 4 | 0 |
| STR_only__beam_moved__member_added__column_added | beam 12FE −150 mm, extra bracing in chute, column on drive | 3 / 3 | 0 |
| Both_drawings__6_defects | pulley rotated 3°, chute, motor, beam 124F −400 mm, bracing, column | 6 / 6 | 0 |
| Interacting__pulley_AND_the_beam_under_it_both_moved | pulley +300 mm **and** the beam under it −150 mm, drive +200 mm | 3 / 3 | 0 |
| Everything_at_once__7_detectable___1_undetectable_ | 8 defects across both drawings | 7 / 7 (+ the no-steel motor correctly silent) | 0 |

The last pair was also run through the full app (upload → automatic grid →
clash list): 22 critical, 3 warnings, 9 to review — the same as the bench.

Re-run: `python tools/defect_bench.py "TP-104 MECH GA (1).dxf" "TP-104 STR GA (1).dxf" --combined --save`
