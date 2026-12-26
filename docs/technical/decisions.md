# Decision log

One short paragraph per decision, newest last: what was decided, why, and what was left out. Generic decisions (docs in the repository, pull requests, pure moves apart, release by one command) come from the template and are written in [the conventions](../../CONVENTIONS.md); only this project's own decisions are here.

## Python first, the engine free of the window (2026-10)

Decided: the first version is written in Python with NumPy and PyQt6, and the brush engine does not import Qt.
Why: Python can make almost any proof of concept, and its code can be translated to other languages such as Rust. An engine without a window can also be tested on its own.
Left out: a GPU path and any other language for now (a Rust port is on the roadmap).

## Pixel centres are at i + 0.5 (2026-10)

Decided: document space is continuous, pixel i covers [i, i+1), and distances are measured from pixel centres to the dab centre.
Why: measuring from the integer index shifted every dab half a pixel right and down of the cursor. With the centre convention a dab lands exactly under the pointer; in a test the dab's centre of mass was within 0.01 pixel of the requested position.
Left out: snapping dabs to the pixel grid. Only an optional pencil mode does that (**Snap tiny hard (1 px)**), and it is off by default because it removes all partial coverage.

## A stroke is a coverage buffer, not repeated blending (2026-10)

Decided: each dab adds to a per-stroke float coverage buffer, and the pixels are recomputed from a snapshot taken when the stroke began. Flow is per dab; Opacity is a ceiling for the whole stroke. Build-up and Max are the two ways overlaps combine.
Why: blending each dab into 8-bit pixels loses precision on every pass and cannot make Opacity a true ceiling.
Left out: compositing in linear light (listed under Later in the roadmap).

## Smoothing does not depend on the device's event rate (2026-10)

Decided: the stabilizer is a pulled string (up to 80 px) or a time-based low-pass (up to 150 ms) that uses the event timestamps. On release the tip catches up with the pointer unless that is switched off. The 80 px and 150 ms are chosen by feel, not measured from another program.
Why: the first version moved a fixed fraction per event, so the same setting gave 91 px of lag at 60 Hz and 6 px at 1000 Hz, and strokes ended short of the pointer.
Left out: smoothing of pressure.

## NPZ files load without pickle (2026-10)

Decided: the stroke file stores its settings as JSON text and `load_stroke_npz` never enables pickle.
Why: loading a pickle can run code from the file.
Left out: reading version 1 files (they need pickle). The loader refuses them and says to export again.

## Adopt the house guidelines in proportion (2026-12)

Decided: this project follows the guidelines, but as a prototype: the template's release workflow, issue forms and recipe folders are not copied. The roadmap lists what remains (tests, the engine split, a versioned stroke file).
Why: the recipe for Python tools says small experiments do not need all of it, and an empty release workflow only adds noise before the first release.
Left out: `release.yml` (add it with the first version in `version-files.json`) and issue forms.

## Tests use unittest and check numbers, not pictures (2026-12)

Decided: engine tests use the standard library `unittest`, build small sheets and check measured values (centre of mass, lag in pixels, number of coverage levels). They do not compare whole images.
Why: nothing has to be installed but NumPy, and a pixel-exact comparison breaks on another NumPy or processor without meaning anything is wrong.
Left out: a test of the window; it needs a display (see [Tests](testing.md)).

## The engine is split by responsibility; one module touches the disk (2026-12)

Decided: spline maths, smoothing, the dab profile and the stroke files each have their own module. `stroke_io.py` is the only code that reads or writes files; `BrushEngine` keeps its public methods (`export_stroke_csv`, `export_stroke_npz`, `load_stroke_npz`) and passes plain data across.
Why: one reason to change per file, and pure logic apart from the disk. A new file format or a new smoothing mode now touches one module.
How it was checked: the move changed no behaviour. 630 strokes (7 brushes × 15 settings × 6 paths, each with a second stroke on top) gave identical pixels, dab records, smoothed paths and dirty rectangles before and after, and the CSV bytes, the NPZ arrays and the loader output were identical. The unit tests were not changed.
Left out: splitting `canvas.py` (see [Architecture](architecture.md)).

## The stroke file is versioned and refuses what it cannot read (2026-12)

Decided: the NPZ stroke file carries a `header` with `file_type`, `schema_version` (3) and `min_reader_version`. Older files are migrated in memory one step at a time; newer files that only added things open and keep what this version does not know; files that need a newer program, other kinds of file and damaged files are refused with a plain message. The CSV stays export-only, with no promise about reading it back.
Why: a file saved today should open next year, and a file from a newer program must never be damaged by an older one. The first two prototype builds already wrote two different layouts, so the promise starts now.
Also decided: the program has a version number (`0.1.0`, in `app_version.py`, kept equal by `scripts/version.mjs`), because `min_reader_version` needs something to compare with. There is no release workflow yet.
Left out: reading version 1 files (they need pickle, which can run code from the file); a "Load stroke" button (the loader is for programs and for the replay feature on the roadmap); a backup before saving, because the program never changes a stroke file it has opened and only writes a file you chose in the save dialog.

## MIT instead of CC0 (2026-12)

Relicensed from CC0-1.0 to MIT for consistency with other projects and clearer international handling.

## The aim is a brush description other formats can translate into (2026-12)

Decided: the long-term aim is a language-neutral description of a brush (the [brush description](brush-ir.md), a draft) that the engine reads, so that brushes from other painting programs can be translated into it later. The Python app stays the readable reference. A Rust version follows once both versions pass the same [test vectors](test-vectors.md). This decision changes documents only; no code changes yet.
Why: the author wants, in the mid to long term, an engine that can translate brush types from other painting programs, and plans to move the engine from Python to Rust. One shared description and shared numeric test cases make both of those checkable. Different programs behave differently, so each translation is to carry a report of what was exact, approximate or dropped, not a promise of identical results.
Left out: importers and tips from images (on the roadmap under Later, not scheduled); writing brush files for other programs; shipping other people's brush files or any code from other programs; a GPU path. Which formats may be read, and under what terms, is checked for each format when its importer is written, and is not decided here. The roadmap's "not a copy of any editor's brush" and "not a brush-tip designer" lines were reworded to match.
