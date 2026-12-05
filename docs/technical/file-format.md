# File format

The app writes two kinds of file for the last stroke. Rules for compatibility are in [the conventions](../../CONVENTIONS.md#3-data-and-compatibility).

## CSV (export only)

For people and spreadsheets. The app never reads a CSV back, so it makes no promise about old files being readable: a column is only ever **added at the end** of the settings block, never renamed.

One header row, then rows of three kinds (`kind`): `input`, `stabilized`, `dab`.

| Column | Meaning |
|---|---|
| `kind` | `input` (raw pointer sample), `stabilized` (smoothed path point), `dab` |
| `index` | Position in its own kind, from 0 |
| `t_ms` | Milliseconds since the stroke began |
| `x`, `y` | Document pixels; the centre of the top-left pixel is 0.5, 0.5 |
| `pressure` | 0 to 1 (a mouse gives 1) |
| `tilt_x_deg`, `tilt_y_deg` | Pen tilt in degrees (empty for dabs) |
| `diameter`, `dab_alpha`, `peak_alpha` | Dabs only: size after pressure, strength (Flow × pressure when pressure drives opacity), and the strongest value the dab wrote |
| `brush_size` … `stabilizer_catch_up` | The brush settings, repeated on every row: `brush_size`, `hardness`, `spacing`, `flow`, `opacity`, `accum_mode`, `pressure_size`, `pressure_opacity`, `snap_tiny_hard`, `stabilizer`, `stabilizer_mode`, `stabilizer_catch_up` |

## NPZ (for programs)

A compressed NumPy archive written by `BrushEngine.export_stroke_npz` and read by `BrushEngine.load_stroke_npz` (pickle is never enabled).

| Key | Content |
|---|---|
| `header` | JSON text: `file_type` (`procedural-brush-stroke`), `schema_version` (now 3) and `min_reader_version` (the lowest program version that reads the file safely, now `0.1.0`) |
| `inputs` | float64 array, N × 6: x, y, pressure, tilt_x, tilt_y, t (seconds) |
| `stabilized` | float64 array, M × 6, same columns |
| `dabs` | float64 array, K × 7: x, y, pressure, diameter, dab_alpha, peak_alpha, t (seconds) |
| `settings` | JSON text with the brush settings (`brush_size`, `hardness`, `spacing`, `flow`, `opacity`, `accum_mode`, `pressure_size`, `pressure_opacity`, `pressure_min_size`, `snap_tiny_hard`, `stabilizer`, `stabilizer_mode`, `stabilizer_catch_up`, `min_step`, `color`) |

### What happens when a file is opened

`BrushEngine.load_stroke_npz` (in `stroke_io.py`) opens the file and turns an older one into the current layout with the steps in `stroke_migrations.py`, one version at a time. Nothing is ever written back to the file that was opened.

| The file is | Result |
|---|---|
| Version 3 | Opens. |
| Version 2 (no `header`, a bare `schema` number) | Opens; migrated to 3 in memory. |
| Version 1 (settings pickled, no `schema`) | Refused: "Old-format stroke file … Re-export it with this version." |
| From a newer version that only added things | Opens. Unknown header fields, settings and arrays are returned (`header`, `settings`, `extra_arrays`) and `write_npz` writes them back, keeping the higher `schema_version` and `min_reader_version`, so an older program never makes a newer file look older. |
| From a newer version with a higher `min_reader_version` | Refused: "This stroke needs version X or newer of the program … Update the program to open it; the file has not been changed." |
| Another kind of file (`file_type` differs, no `header`, not an archive) | Refused: "This is not a stroke file made by this program …" |
| Damaged (missing part, broken JSON, unreadable version) | Refused with a message that says to export the stroke again. |

All refusals are `StrokeFileError` (a `ValueError`) with a message written for the person, not a stack trace.

### Rules for changing the format

1. Add fields without raising the version when an older program can safely ignore them; add a line to the history below.
2. Raise `schema_version` and add a migration step (`stroke_migrations.py`) when the layout changes. Never edit a step that has been released; add a new one and a test that builds a file of the old version by hand (`tests/test_stroke_migrations.py`).
3. Raise `MIN_READER_VERSION` (in `stroke_io.py`) only when an older program would **misread** the file.
4. A change to this format goes in the same pull request as its documentation and its changelog entry.

The program writes a stroke file only when you press **CSV** or **BIN** and choose a name (the save dialog asks before replacing a file), and it never changes a file it has opened. So there is no backup step after an upgrade.

## Version history

| Version | What changed |
|---|---|
| 1 | Settings stored as a pickled object array and no `schema` key. Not readable without enabling pickle; the loader refuses it with a plain message. |
| 2 | `schema` key; settings as JSON text; arrays as float64; adds `stabilized`, `pressure_min_size`, `stabilizer_mode`, `stabilizer_catch_up`, `min_step`, `color`. |
| 3 | `header` (file_type, schema_version, min_reader_version) replaces the bare `schema` number. Nothing else changed, so version 2 files migrate by adding the header. |
