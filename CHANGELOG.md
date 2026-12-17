# Changelog

What changed for users, newest first. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [Semantic Versioning](https://semver.org/). Write for the people who use the program, not for developers.

## [Unreleased]

### Added
- The first public prototype: a round brush with sub-pixel placement (hard and soft), Flow and Opacity, build-up and maximum accumulation, pressure and tilt from a tablet, stroke smoothing, zoom and pan, a pixel grid, a debug overlay and CSV and NPZ export of a stroke.
- Documentation: a getting-started guide, a guide to every setting and to exported files.

### Changed
- Strokes saved with **BIN** now say what they are and which program version can open them (stroke file format 3). Files saved by the earlier prototype still open. A file from a newer program that this one cannot read safely is refused with a message, and never changed.
- `Run.bat` now stays open when the app stops with an error, so the message can be read.
- Relicensed from CC0-1.0 to MIT for consistency with other projects and clearer international handling.