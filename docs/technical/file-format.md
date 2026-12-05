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
| `inputs` | float64 array, N × 6: x, y, pressure, tilt_x, tilt_y, t (seconds) |
| `stabilized` | float64 array, M × 6, same columns |
| `dabs` | float64 array, K × 7: x, y, pressure, diameter, dab_alpha, peak_alpha, t (seconds) |
| `schema` | integer, the format version (now 2) |
| `settings` | JSON text with the brush settings (`brush_size`, `hardness`, `spacing`, `flow`, `opacity`, `accum_mode`, `pressure_size`, `pressure_opacity`, `pressure_min_size`, `snap_tiny_hard`, `stabilizer`, `stabilizer_mode`, `stabilizer_catch_up`, `min_step`, `color`) |

### Not yet in place

The conventions ask every saved format for `file_type`, `min_reader_version`, migrations and a refusal of files from a newer version. The NPZ has only `schema` so far. That is a separate change ([roadmap](../../ROADMAP.md)).

## Version history

| Version | What changed |
|---|---|
| 1 | Settings stored as a pickled object array and no `schema` key. Not readable without enabling pickle; the loader refuses it with a plain message. |
| 2 | `schema` key; settings as JSON text; arrays as float64; adds `stabilized`, `pressure_min_size`, `stabilizer_mode`, `stabilizer_catch_up`, `min_step`, `color`. |
