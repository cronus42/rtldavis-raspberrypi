# Contributing

## Development setup
```
cd bridge
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

## Running tests and lint
```
cd bridge
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/mypy weatherbridge
```

## Pull requests
- Tests must pass (`pytest`).
- `ruff check .` and `mypy weatherbridge` must report no issues.
- Keep changes scoped; avoid unrelated formatting diffs.
- Do not commit secrets, credentials, or station-specific values (station ID,
  API keys, WiFi credentials, elevation). Use the placeholder values already
  present in `README.md`/`provisioning/setup-pi.sh`/tests as a reference.
