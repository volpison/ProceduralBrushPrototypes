# Tests

## Running the tests

From the repository root:

```
node --test "scripts/*.test.mjs"   # tests of the docs, header and version scripts
node scripts/check-docs.mjs        # links, heading links and the docs index
node scripts/check-headers.mjs     # SPDX lines in source files
node scripts/version.mjs show      # the version found in every file listed in version-files.json
```

Node 20.11 or newer is needed for these scripts.

## What the tests cover

Only the scripts and the documentation are checked automatically today. The Python code is checked by hand: run the app and paint (see below). Unit tests for the engine are the next step ([roadmap](../../ROADMAP.md)).

By hand, before a release: start the app, paint a hard and a soft stroke, zoom to 1600 %, switch on the grid and the debug paths, press **CSV** and **BIN**, and check that both files are written. The window part (PyQt6) needs a display, so CI does not run it.

## What CI does

`.github/workflows/ci.yml` runs on every push to `main` and every pull request. It runs the script tests and the two checks on Linux. Those scripts are plain Node and behave the same on every system.

## Writing a test

- A new pure rule gets a test in the matching file.
- A change to the data format also gets a migration test: an older file still opens and is repaired.
- Compare paths with forward slashes; never assume the machine's separator.
- A bug fix starts with a test that fails for the bug.
