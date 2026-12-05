# Getting started

This app lets you paint strokes and look closely at how each stroke is built. It is a study tool: it does not open or save pictures.

## Start it

1. Install Python 3.9 or newer.
2. Open a terminal in the `ProceduralBrushPrototype_Python` folder and run `pip install -r requirements.txt` once.
3. Run `python main.py`. On Windows you can double-click `Run.bat` instead.

A window opens with the settings on the left and a white sheet on the right.

## Paint your first stroke

1. Press the left mouse button on the white sheet and drag. A pen on a tablet works too and adds pressure.
2. Change **Size**, **Hard** and **Space** on the left and paint again. The next stroke uses the new values.
3. Press **Clear** to wipe the sheet and start over.

## Look closely

1. Zoom in with the mouse wheel, the **+** button or the preset buttons (400 %, 800 %, 1600 %).
2. Tick **Pixel grid (G)** to see single pixels.
3. Tick **Debug paths (D)** and paint a stroke. After you lift the pen you see blue squares for the raw pointer samples, green dots for the smoothed path and red crosses for the centre of every dab.
4. Move the pointer over the sheet. The bottom right shows the exact position, the colour of the pixel under the pointer, the pen pressure and how many pointer events per second your device sends.

## Move around

- **Zoom:** mouse wheel (around the pointer), or **+**, **−** and **0** (back to 100 %).
- **Pan:** hold **Space** and drag, or drag with the middle mouse button.

## Where is my work kept?

Nowhere, on purpose. The sheet is not saved, and **Clear** cannot be undone. If a stroke matters, export it first: see [Exporting a stroke](exporting-strokes.md).

## What if something goes wrong?

| You see | What to do |
|---|---|
| "No stroke data to export — draw first" | Paint a stroke, then press **CSV** or **BIN** again. |
| The window closes at once (Windows) | Start with `Run.bat`: it stays open and shows the error. |
| `No module named PyQt6` or `numpy` | Run `pip install -r requirements.txt` in the `ProceduralBrushPrototype_Python` folder. |
| Nothing changes when you press a key | Click once on the sheet so it has the keyboard focus. |

See also: [Brush settings](brush-settings.md).
