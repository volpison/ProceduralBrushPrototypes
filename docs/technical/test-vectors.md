# Test vectors (draft)

> **Status: draft. No vectors exist yet and no code reads them.** This page fixes the format so the first ones can be written and so a Rust version can use them later. The decision is in [the decision log](decisions.md#the-aim-is-a-brush-description-other-formats-can-translate-into-2026-12).

A *test vector* is one small, language-neutral case: brush settings and an input path go in, measured numbers come out. Every implementation (the Python engine now, a Rust one later) runs the same files and must give the same numbers within the tolerance each file states. It follows the rule in [Tests](testing.md): check numbers, not pictures.

## Where they live

In a folder `test-vectors/` at the repository root, not inside the Python folder, because they belong to no language. One JSON file per case, named after what it shows, for example `line-shifted-quarter-pixel.json`.

## One file

```json
{
  "file_type": "procedural-brush-test-vector",
  "schema_version": 1,
  "min_reader_version": "0.1.0",
  "name": "Line shifted by a quarter pixel",
  "what_it_shows": "A hard 8 px brush on a horizontal line moved down by a quarter pixel puts the coverage's centre of mass about a quarter pixel lower.",
  "sheet": { "width": 64, "height": 32 },
  "brush": { "brush_size": 8, "hardness": 1.0, "spacing": 0.1, "flow": 1.0, "opacity": 1.0,
             "color": [25, 25, 25], "min_step": 0.5, "accum_mode": "buildup",
             "pressure_size": true, "pressure_opacity": true, "pressure_min_size": 0.18,
             "snap_tiny_hard": false,
             "stabilizer": 0.0, "stabilizer_mode": "string", "stabilizer_catch_up": true },
  "input": [ [8.0, 16.25, 1.0, 0, 0, 0.00], [56.0, 16.25, 1.0, 0, 0, 0.40] ],
  "expect": {
    "dab_count": null,
    "first_dab": { "x": 8.0, "y": 16.25, "diameter": 8.0, "dab_alpha": 1.0 },
    "last_dab":  { "x": 56.0, "y": 16.25, "diameter": 8.0, "dab_alpha": 1.0 },
    "coverage": { "sum": null, "max": 1.0, "centre_of_mass": [null, null] }
  },
  "tolerance": { "position_px": 1e-6, "coverage": 1e-5 }
}
```

Values shown as `null` are not filled in: this page only fixes the shape, and real files hold numbers produced by the Python engine.

| Part | Meaning |
|---|---|
| `brush` | **Every** setting in the `settings` key of [the NPZ file](file-format.md#npz-for-programs), none left out. A vector has no defaults to fall back on: two implementations with different defaults would paint different dabs from the same file. A reader refuses a vector with a missing setting. When the [brush description](brush-ir.md) is implemented, vectors move to it with a version step. |
| `input` | Rows of x, y, pressure, tilt_x, tilt_y, t (seconds), the same columns as `inputs` in the NPZ file |
| `expect` | Only what is measured: the number of dabs, the first and last dab, the sum, maximum and centre of mass of the coverage. Short strokes may also list every dab. |
| `tolerance` | How far a result may differ. Explicit in every file, because 32-bit and 64-bit floating point give slightly different results. |

## Rules

- **The Python engine writes them; people review them.** A script in the Python folder generates the files, and they are committed. Generating a vector is not the same as checking it: read the numbers and ask whether they make sense. For example, moving the 8 px hard line above by a quarter pixel moves its centre of mass by about a quarter pixel: measured with the Python engine, 0.26 px, not exactly 0.25, because coverage is sampled at pixel centres and the edge has a transition band. "About" is fine for a sanity check; the expected value in the file is the measured one.
- **A vector is never edited to make a test pass.** Changing an expected value is a behaviour change: its own pull request, with the reason in [the decision log](decisions.md).
- **A pure move leaves every vector unchanged.** That is how a split or a port proves it did not change behaviour.
- **Another language does not get its own copy.** It reads the same files.
- **Versioned like every other format** (see [file format](file-format.md)): a new field is added, never renamed; a reader keeps fields it does not know.

## First cases (planned)

- Lines shifted by 0, ¼, ½ and ¾ pixel: the centre of mass moves by about the same amount (the measured values are what the files hold)
- A 1 px hard brush keeps partial coverage when it sits between pixels
- Build-up against maximum accumulation, and Flow against Opacity on the same path
- Pressure to size, and pressure to dab strength, on a path with changing pressure
- Even dab spacing on a circle
- Smoothing is **not** in the first set: it depends on timestamps and needs its own cases

## What vectors do not cover

The window, pointer events, speed, and anything a person judges by eye. Those are checked by running the app, as described in [Tests](testing.md).
