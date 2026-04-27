# climate-rating

A foundation for the climate rating pipeline.

## Current scope

- Provider loading with `file_drop` and `api` configuration modes.
- Bronze, silver, and gold data outputs.
- Basic 2024 V2 rating logic with post-score overrides.
- Local fixture data for development.
- A small Python module entrypoint for end-to-end runs.

## Project layout

- `src/climate_rating`: package source.
- `config`: environment, provider, and methodology settings.
- `references`: methodology reference tables.
- `fixtures`: local provider extracts and override data.
- `tests`: small smoke and logic tests.

## Run

```bash
cd cr-tool
PYTHONPATH=src python3 -m climate_rating.orchestration.full_run
```

- `CLIMATE_RATING_ENV`: environment profile, defaults to `local`.
- `CLIMATE_RATING_AS_OF_DATE`: defaults to the environment profile date.

## Local outputs

The local profile writes run artifacts under `data/local/<as_of_date>/`:

- `bronze`: raw provider snapshots.
- `silver`: normalized issuer and indicator tables.
- `gold`: scored issuer outputs and a simple summary manifest.

## Tests

```bash
cd cr-tool
PYTHONPATH=src python3 -m unittest discover -s tests -p "test_*.py"
```

## Notes

- The V2 threshold is configurable and still treated as provisional.
- The local implementation uses CSV and JSON so it stays lightweight.
