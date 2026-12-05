# Tests

## Running the tests

From the repository root:

```
node --test "scripts/*.test.mjs"   # tests of the docs, header and version scripts
node scripts/check-docs.mjs        # links, heading links and the docs index
node scripts/check-headers.mjs     # SPDX lines in source files
node scripts/version.mjs show      # the version found in every file listed in version-files.json
```

Node 20.11 or newer is needed for these scripts. Then, for the Python code:

```
cd ProceduralBrushPrototype_Python
pip install numpy                          # the engine tests need NumPy only, not PyQt6
python -m unittest discover -s tests       # unit tests of the brush engine (standard library)
```

## What the tests cover

| Tests | What they check |
|---|---|
| `tests/test_brush_engine.py` | Dab placement (the centre of mass of a dab is where it was asked, to 0.01 pixel), spacing, the 1 px hard brush keeping partial coverage, Flow, Opacity and accumulation, pressure to size and to opacity separately, smoothing (lag independent of the device rate, catch-up) and the stroke records |
| `tests/test_stroke_files.py` | The CSV rows and columns, an exact NPZ round trip, loading without pickle, the header of a new file |
| `tests/test_stroke_migrations.py` | A version 2 file (built by hand) opens and migrates; version 1, foreign, damaged and too-new files are refused in plain words and left unchanged; what a newer version added is kept when a stroke is written back; every migration step moves the version up by exactly one |

The tests use the standard library `unittest`, so nothing but NumPy has to be installed. They were checked by breaking the engine on purpose (distance from the integer pixel index, snapping on by default, smoothing per event, no catch-up): each break fails at least one test. The file-format tests were checked the same way (a step that forgets the version, a reader that ignores `min_reader_version` or `file_type`, a writer that drops unknown arrays or lets a newer file look older).

The window (`canvas.py`, `main.py`) is checked by hand. It needs a display, so CI does not run it. By hand, before a release: start the app, paint a hard and a soft stroke, zoom to 1600 %, switch on the grid and the debug paths, press **CSV** and **BIN**, and check that both files are written. The window part (PyQt6) needs a display, so CI does not run it.

## What CI does

`.github/workflows/ci.yml` runs on every push to `main` and every pull request. The `docs` job runs the script tests and the two checks on Linux; those scripts are plain Node and behave the same on every system. The `python` job runs the unit tests on Windows, the platform users have, with Python 3.9 (the oldest version the README names) and 3.12.

## Writing a test

- A new pure rule gets a test in the matching file.
- A change to the data format also gets a migration test: an older file still opens and is repaired.
- A test builds its own tiny sheet (a few hundred pixels) and checks numbers, not pictures: a pixel-exact picture would break on another NumPy or another processor.
- Compare paths with forward slashes; never assume the machine's separator.
- A bug fix starts with a test that fails for the bug.
