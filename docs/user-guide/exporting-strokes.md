# Exporting a stroke

The app can save the **last stroke** you painted, so you can study it in a spreadsheet or load it in a program. It saves nothing by itself. A new stroke replaces the previous one, and **Clear** forgets it.

## Save a stroke

1. Paint a stroke.
2. Press **CSV** for a table you can open in a spreadsheet, or **BIN** for a compact file made for programs (NPZ).
3. Choose a folder and a name, and press Save. For a few seconds the status bar at the bottom shows "Saved" and the path.

If you press the button before painting anything, the status bar says "No stroke data to export — draw first".

## What is in a CSV file

One row per item. The column `kind` says what the row is:

| kind | What it is |
|---|---|
| `input` | A raw pointer sample, as the mouse or pen reported it. |
| `stabilized` | A point of the smoothed path that the dabs followed. |
| `dab` | One dab: its centre, size (`diameter`), strength (`dab_alpha`) and the strongest value it wrote (`peak_alpha`). |

`t_ms` is the time in milliseconds since the stroke began. Positions (`x`, `y`) are in pixels of the sheet and can have a fraction: the centre of the top-left pixel is at 0.5, 0.5. The brush settings used are repeated at the end of every row.

The full description of both formats is in [File format](../technical/file-format.md).

## Tips

- Exported files are ignored by Git on purpose (`*.csv` and `*.npz`), so they do not end up in the repository.
- Use CSV to look at numbers by eye, and BIN when a program reads the stroke: it is smaller and keeps full precision.
- A BIN file records which version of the program made it. If you open one made by a newer program than yours, you get a message that says which version you need; the file is never changed. A very old BIN file (from before the file format was versioned) must be exported again.
