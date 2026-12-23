# Documentation

Every page of the documentation. The docs check fails if a page is missing here.

## For users

| Page | What it covers |
|---|---|
| [Getting started](user-guide/getting-started.md) | Install, run, paint a first stroke, move around, what to do when something goes wrong |
| [Brush settings](user-guide/brush-settings.md) | Every control in the left panel |
| [Exporting a stroke](user-guide/exporting-strokes.md) | Saving the last stroke as CSV or NPZ and what the columns mean |

## For developers

| Page | What it covers |
|---|---|
| [Contributing](contributing.md) | How changes are made, what CI does, how a release is made and where the version lives |
| [Architecture](technical/architecture.md) | How the code is organised and how to add a feature |
| [File format](technical/file-format.md) | The CSV and NPZ files, their versions and the compatibility rules |
| [Brush description (draft)](technical/brush-ir.md) | The planned language-neutral description of a brush, how today's settings map to it, and how other programs' brushes would be translated |
| [Test vectors (draft)](technical/test-vectors.md) | The planned shared test cases that Python and a later Rust version must both pass |
| [Tests](technical/testing.md) | How the project is tested and what CI checks |
| [Decision log](technical/decisions.md) | What was decided, and why |
