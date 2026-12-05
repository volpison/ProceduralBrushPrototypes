# Architecture

How the code is organised, for a developer who is new to it. The rules are in [the conventions](../../CONVENTIONS.md): one reason to change per file, pure logic apart from the machine, one boundary to the outside world.

## Layers

```
  main.py         the window: sidebar, zoom bar, status bar (thin: shows values, calls the canvas)
        │
  canvas.py       the view: zoom and pan, mouse and tablet input, overlays, the pointer readout
        │
  brush_engine.py the brush: stroke state, dabs, accumulation (it calls the four below)
        │
  spline.py        centripetal Catmull-Rom sampling          pure maths
  stabilizer.py    smoothing: pulled string and low-pass      pure, tiny state
  dab_profile.py   the radial alpha profile of one dab        pure maths
  stroke_io.py     CSV and NPZ files                          the one door to the disk
  stroke_migrations.py  older stroke files → the current layout   pure
  app_version.py   the program's version number               one line
```

The engine modules import NumPy and the standard library, and nothing from Qt. They can be run and tested without a screen. `canvas.py` and `main.py` need PyQt6.

## Folders

| Folder | What it holds |
|---|---|
| `ProceduralBrushPrototype_Python/` | The Python version of the app: the modules above, `requirements.txt` and `Run.bat`. A port to another language gets a sibling folder. |
| `ProceduralBrushPrototype_Python/tests/` | Unit tests of the engine, mirroring its modules. |
| `docs/` | The user guide (`user-guide/`) and these technical pages (`technical/`). |
| `scripts/` | Checks that run in CI: docs links and index, source file headers, version consistency. They are Node scripts copied from the project template. |

## Conventions inside the engine

- **Document space is continuous.** Pixel (i, j) covers [i, i+1) × [j, j+1); its centre is (i + 0.5, j + 0.5). A dab at (x, y) is centred exactly there. This is why the hover preview and the engine agree. See [the decision log](decisions.md).
- **A dab is calculated, not copied.** Each dab is evaluated from its fractional centre, so every sub-pixel offset gives its own anti-aliased footprint.
- **A stroke is a pipeline:** pointer samples → smoothing (the tip) → centripetal Catmull-Rom spline → dabs placed at equal arc length → per-stroke coverage buffer → pixels recomposited from a snapshot taken when the stroke began.

## Known structure debt

`canvas.py` holds three reasons to change: the view (zoom and pan), the input (mouse and tablet) and the overlays (grid, hover preview, debug paths, pointer readout). It is not split yet because the window cannot be run in the cloud, and a pure move has to be shown to change nothing. Split it where a person can run the app and compare.

## How to add a feature

For a new brush parameter (for example roundness):

1. Add the value to `BrushEngine` and use it in `_stamp`.
2. Add a setter to `Canvas` and a control in `MainWindow`, using the same word in the label and in [Brush settings](../user-guide/brush-settings.md).
3. Add the value to both exports (`stroke_io.py` and the settings built in `brush_engine.py`) and to [File format](file-format.md) in the same pull request.
4. Add a line to [the changelog](../../CHANGELOG.md).

If a feature needs changes in many other places, fix the structure first, in its own pull request.
