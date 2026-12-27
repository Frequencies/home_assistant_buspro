# Buspro tests

Buspro tests are colocated with the integration module for easier extraction/publishing.

## Layout

- `buspro_protocol/` — protocol/library behavior (`pybuspro`): device telegram
  parsing (`test_*_parsing.py`), settings protocols, transport assumptions.
- `buspro_integration/` — Home Assistant integration behavior: config flow,
  setup, platforms and services, catalog, managed-device logic, normalization.
- `bootstrap.py` — minimal Home Assistant stubs so tests run without
  installing Home Assistant.

## Naming conventions

- Test files: `test_<scope>.py`
- Test classes: `<Scope>Test` or `<Scope>ProtocolTest`
- Keep protocol and integration concerns in separate files.

## Import/path convention

Tests in these folders should resolve the Buspro module root with:

```python
Path(__file__).parents[2]
```

(Example: from `custom_components/buspro/tests/buspro_protocol/test_*.py`, `parents[2]` is `custom_components/buspro`.)

## Run examples

CI runs every `test_*.py` as a script with
`PYTHONPATH=<repo>:<repo>/custom_components/buspro`:

```bash
python3 custom_components/buspro/tests/buspro_protocol/test_sensor_protocol.py
python3 custom_components/buspro/tests/buspro_integration/test_device_catalog.py
```
