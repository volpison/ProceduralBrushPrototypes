# Brush description (draft)

> **Status: draft. Nothing in the code uses this yet.** The Python app still keeps its settings as flat fields on `BrushEngine`. This page says where they are going and why; field names may change before the first implementation. The decision is in [the decision log](decisions.md#the-aim-is-a-brush-description-other-formats-can-translate-into-2026-12).

The *brush description* (the "IR", for internal representation) is plain data that says what a brush is. The engine reads it and paints; it contains no behaviour. The Python and, later, Rust engines read the same description, and importers for other programs' brushes would produce it.

## Rules

- **Data only.** A description can be saved as JSON, compared and copied. All code stays in the engine.
- **Versioned from the start.** It carries `file_type` (`procedural-brush`), `schema_version` and `min_reader_version`, and follows the same rules as [the stroke file](file-format.md): migrate one version at a time, keep fields it does not know and write them back. A newer file that only added fields opens; a file whose `min_reader_version` is higher than the reader's version is refused with a plain message.
- **Same units as the engine today.** Sizes in document pixels, strengths from 0 to 1, positions with pixel centres at i + 0.5 (see [Architecture](architecture.md)).
- **Honest about gaps.** What a description cannot say is kept in `extras` (see below), not thrown away.

## Shape

```json
{
  "file_type": "procedural-brush",
  "schema_version": 1,
  "min_reader_version": "0.1.0",
  "name": "Soft round",
  "tip": { "kind": "round", "hardness": 0.8 },
  "size": {
    "base": 24,
    "inputs": [ { "input": "pressure", "curve": [[0, 0.18], [1, 1]] } ]
  },
  "spacing": { "fraction": 0.1, "min_step_px": 0.5 },
  "emission": { "mode": "distance" },
  "flow": {
    "base": 0.6,
    "inputs": [ { "input": "pressure", "curve": [[0, 0], [1, 1]] } ]
  },
  "opacity": { "base": 1.0 },
  "accumulation": "buildup",
  "smoothing": { "strength": 0.3, "mode": "string", "catch_up": true },
  "color": [0, 0, 0],
  "extras": {}
}
```

### Dynamic value

Size, flow and opacity are each a *dynamic value*: a number that can change along the stroke.

| Field | Meaning |
|---|---|
| `base` | The value with no input applied |
| `inputs` | A list of `{ "input": …, "curve": … }`. Each reads one input and a curve turns it into a multiplier of `base`. |
| `jitter` | Later: random variation, seeded so a stroke can be repeated exactly |

Inputs planned: `pressure`, `tilt_x`, `tilt_y`, `speed`, `direction`, `distance` (along the stroke, for fading) and `time`. Only `pressure` exists in the app today.

A curve is a list of `[input, multiplier]` points, joined by straight lines. This is the simplest form that can say what the app does now; whether it must be able to say more (smooth curves) is an open question.

### Emission

`distance` places dabs along the path by arc length, which is what the app does today. `time` (airbrush-style brushes that keep emitting while the pen is still) is planned and not specified.

## How today's settings map

| Today (`BrushEngine`) | In the description |
|---|---|
| `size` | `size.base` |
| `pressure_size`, `pressure_min_size` | When `pressure_size` is on: `size.inputs` holds `pressure` with a curve from `pressure_min_size` at 0 to 1 at 1. When it is off, there is **no** pressure input (the engine then uses the base size at every pressure), and the stored `pressure_min_size` goes to `extras` so it is not lost. |
| `hardness` | `tip.hardness` |
| `spacing` | `spacing.fraction` (of the diameter) |
| `min_step` | `spacing.min_step_px` |
| `flow` | `flow.base` |
| `pressure_opacity` | When on: `flow.inputs` holds `pressure` with a curve from 0 to 1 (the engine computes the dab's strength as Flow × pressure). When off, there is **no** pressure input and the strength is the base Flow at every pressure. |
| `opacity` | `opacity.base`, the per-stroke ceiling; it has no inputs yet |
| `accum_mode` | `accumulation` (`buildup` or `max`) |
| `stabilizer`, `stabilizer_mode`, `stabilizer_catch_up` | `smoothing.strength`, `.mode`, `.catch_up` |
| `color` | `color` |
| `snap_tiny_hard` | **Not carried over (proposal).** It is a workaround for one case, off by default, and not a property of a brush. It stays in the Python app only. |

Two things to settle before the first implementation:

- **A label that does not match.** The app calls the toggle **Pressure → Opacity**, but the engine scales the dab's strength, which is Flow, not the per-stroke Opacity ceiling. In the description it is a pressure input on `flow`. Whether the label should change is a separate decision, with the user guide changing at the same time.
- **Where smoothing lives.** It is a property of how a stroke is captured as much as of a brush; other programs store it with the brush. It is placed in the description for now.

## Translating other programs' brushes (later)

Not scheduled. When it happens, each importer would:

1. Read one format and produce a description plus a **report**: for every setting, whether it was translated *exactly*, *approximately* or *not at all*, and why.
2. Keep what the description cannot express in `extras`, so nothing is silently lost and a round trip can write it back.
3. Be tested with the same [test vectors](test-vectors.md) where the setting exists in both programs, and with strokes painted in the other program and measured here where it does not.

Importers describe behaviour from observation and measurement. They do not copy another program's code, and brush packs by others are not shipped with this project. Reading a person's own brush file so that they can use it elsewhere is the intended use; the terms of each format are checked when its importer is written.

## What a description does not cover

Layers, canvas, blending of the result onto a picture, tablet drivers and the window. Texture, dual brush, scatter, colour dynamics and tips from images are expected to be added as new optional parts, each in its own pull request with its own version step.
