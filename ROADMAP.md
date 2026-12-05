# Roadmap

Where this project is going, and where it is not.

## What this is

A study tool for the rendering core of a procedural brush: placing dabs at fractional pixel positions, hard and soft profiles, Flow versus Opacity, pressure, smoothing and the data a stroke produces. It is meant for people who want to understand how such a brush works, and for porting those ideas to other languages (a Rust version is possible later).

## What it is not

- **Not an image editor.** No layers, selections, filters, colour management or opening and saving of pictures. The canvas is one white sheet that you can clear.
- **Not a copy of any editor's brush.** It describes behaviour from observation and measurement; it does not reproduce another program's code, brush files or presets.
- **Not fast.** Each dab is calculated with NumPy on the CPU. Clarity comes before speed; there is no GPU path.
- **Not a brush-tip designer.** Brushes are round and procedural (size, hardness, spacing). Tips from images and textured brushes are out of scope for now.

## Now

- Adopt the house guidelines: docs ✅, tests ✅, a clear structure for the engine ✅ (the window code is still one big file), a versioned stroke file ✅ ([decision log](docs/technical/decisions.md)).

## Next

Order proposed during development; change it freely.

- ✅ Sub-pixel dab placement with hard and soft profiles
- ✅ Flow and Opacity, with build-up and maximum accumulation
- ✅ Pressure to size and to opacity, tablet tilt recorded
- ✅ Stroke smoothing (pulled string and low-pass) with catch-up on stroke end
- ✅ Debug overlay, pixel grid, hover preview and a live pointer readout
- ✅ Stroke export as CSV and NPZ
- Replay a saved stroke with other settings, to compare results on identical input
- Built-in test strokes (lines shifted by fractions of a pixel, a circle) for repeatable checks
- Plot of the brush profile (opacity against distance from the centre)

## Later

Ideas that are wanted but not scheduled. Moving an idea here is a decision: note it in [the decision log](docs/technical/decisions.md).

- Per-pixel coverage numbers at high zoom
- Roundness and angle, seeded jitter, pressure curve editor
- Linear-light blending as an option
- Undo
- A port to Rust
