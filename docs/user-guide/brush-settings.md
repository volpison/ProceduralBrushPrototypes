# Brush settings

Every control in the left panel, in the words the app uses. Changes apply to the next stroke.

## Brush

| Control | What it does |
|---|---|
| **Size** | Diameter of the brush in pixels (1 to 160). |
| **Hard** | How hard the edge is, 0 % to 100 %. At 100 % the edge is one pixel of smooth blend; lower values add a soft falloff inside the edge. |
| **Space** | Distance between two dabs as a percentage of the size (1 % to 200 %). The app never places dabs closer than half a pixel. |
| **Flow** | Strength of each dab (1 % to 100 %). Dabs that overlap add up. |
| **Opac** | The most a whole stroke can darken a pixel (1 % to 100 %), however many dabs overlap. |

**Flow or Opac?** Flow is per dab: a low Flow with close dabs still builds up to solid. Opac is per stroke: it is a ceiling. Try both at 30 % and paint over the same spot twice.

## Smoothing

| Control | What it does |
|---|---|
| **Strength** | How much the stroke is smoothed, 0 % (off) to 100 %. |
| **Mode** | **Pulled string (px)**: the brush hangs on a rope of up to 80 pixels, so the lag has a fixed limit. **Low-pass (time)**: smooths over up to 150 milliseconds. |
| **Catch-up on stroke end** | When you lift the pen, the stroke runs on to where the pen was lifted. Off: it stops where the smoothed brush is. |

## Accumulation

| Control | What it does |
|---|---|
| **Mode** | **Build-up**: overlapping dabs get denser, like layers of paint. **Max**: only the strongest dab counts, so overlaps add no extra darkness. |

## Dynamics

| Control | What it does |
|---|---|
| **Pressure → Size** | Pen pressure changes the size of the dab (a light touch gives 18 % of the size). A mouse counts as full pressure. |
| **Pressure → Opacity** | Pen pressure changes the strength of the dab. |
| **Snap tiny hard (1 px)** | For brushes of 1 pixel and 95 % hardness or more, snap every dab to a pixel centre. The line becomes all-or-nothing (no soft edge pixels) and overlapping dabs use **Max** whatever the Accumulation mode says. Off by default. |

## Study

| Control | What it does |
|---|---|
| **Pixel grid (G)** | Draws the pixel grid when the zoom is 400 % or more. |
| **Hover dab preview (H)** | Shows the dab under the pointer with its real edge. Off: only a circle. |
| **Debug paths (D)** | Shows, for the last stroke, the raw samples (blue), the smoothed path (green) and the dab centres (red). |

## Actions

| Button | What it does |
|---|---|
| **Clear** | Wipes the sheet. This cannot be undone. |
| **CSV** | Saves the last stroke as a table. See [Exporting a stroke](exporting-strokes.md). |
| **BIN** | Saves the last stroke as an NPZ file. See [Exporting a stroke](exporting-strokes.md). |
