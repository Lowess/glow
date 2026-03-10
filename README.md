# Glow

Glow is a small Flask application for driving WS281x / NeoPixel LED strips. It can
run against real Raspberry Pi hardware or fall back to a built-in simulator, which
makes local development possible on a laptop.

## Features

- Configurable strips, colors, effects, and room layout in `lib/glow/settings.toml`
- Browser-based simulator UI at `/ui` and `/simulator`
- JSON simulator state endpoint at `/simulator/state`
- Optional terminal simulator when hardware is unavailable
- Basic GPIO light control alongside strip rendering

## Requirements

- Python 3.9
- Optional Raspberry Pi hardware with `rpi-ws281x` for real LED output

## Quick Start

```bash
uv sync --extra dev
FLASK_APP=lib/glow FLASK_ENV=development uv run flask run -h 0.0.0.0
```

By default, Glow will use hardware output when the WS281x library is available and
fall back to the web simulator otherwise.

You can force a mode with `GLOW_SIMULATOR_MODE`:

- `web` or `true` to use the browser simulator
- `terminal` to use the terminal renderer
- `hardware` or `false` to prefer physical LEDs

## Development

```bash
make tests
make docs
```

`make tests` runs:

- `tox -e lint`
- `tox -e checkstyle`
- `tox -e coverage`

Coverage output is written to `htmlcov/`, `tests/results/coverage.xml`, and
`tests/results/coverage.svg`.

## Project Layout

- `lib/glow/` application code, effects, strips, simulator, and Flask blueprints
- `bin/` helper scripts for local demos and GPIO experiments
- `tests/units/` unit tests for effects, strips, and simulator behavior
- `docs/sphinx/` Sphinx documentation sources
