# ProceduralBrushPrototypes

**A simple brush stroking app for testing the infrastructure of procedural brush prototypes.**

A small desktop app for studying how the brush of a professional image editor works at its core: where each dab is placed (down to a fraction of a pixel), how hard and soft brushes fall off, how Flow and Opacity differ, and how pressure and smoothing change a stroke. It is a study tool, not an image editor. The first version is written in Python so the ideas are easy to read and easy to port to other languages.

## What you can do

- Paint with a round brush whose position is **not** snapped to whole pixels, hard or soft.
- Change size, hardness, spacing, flow and opacity while you paint.
- Smooth the stroke, and use pen pressure and tilt with a tablet.
- Zoom up to 3200 %, show the pixel grid and see the dab footprint under the cursor.
- Show the raw pointer samples, the smoothed path and every dab centre of the last stroke.
- Export the last stroke (inputs and dabs) as CSV for a spreadsheet, or as NPZ for a program.

## Run it

You need Python 3.9 or newer.

```
cd ProceduralBrushPrototype_Python
pip install -r requirements.txt
python main.py
```

On Windows you can double-click `ProceduralBrushPrototype_Python/Run.bat` instead.

## Read more

| | |
|---|---|
| [Getting started](docs/user-guide/getting-started.md) | Your first stroke, step by step |
| [Documentation](docs/index.md) | Every page: user guide and technical notes |
| [Roadmap](ROADMAP.md) | What this is, what it is not, and what comes next |
| [Changelog](CHANGELOG.md) | What changed |
| [Contributing](docs/contributing.md) | How changes are made |

## Licence

CC0 1.0: public domain to the extent the law allows. See [LICENSE.txt](LICENSE.txt). The code was written mostly with the help of an AI assistant.
