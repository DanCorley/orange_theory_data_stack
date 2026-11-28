# OTF Pipeline: Reverse Engineering Orange Theory Workout Data

This project reverse engineers the Orange Theory Fitness APIs to extract workout
data for local, personal use. **Your data stays local - no data is stored on any
remote server**, prioritizing your privacy.

dlt extracts the API data into DuckLake, dbt builds the marts in the same
catalog, and Lightdash reads those marts directly.

```text
Orange Theory API
  └─ dlt ──> DuckLake / raw
                 └─ dbt ──> DuckLake / marts
                                 └─ Lightdash
```

## Key Features

- **Privacy-focused:** all data processing and storage stay local.
- **Incremental extraction:** bookings use a rolling class-start window, and
  dlt merges updates instead of replacing the whole dataset.
- **DuckLake storage:** raw and transformed data live in one catalog, backed by
  local Parquet files and a local SQLite catalog.
- **Mostly views:** dbt models are views, so new dlt rows flow into Lightdash
  without rerunning dbt. Rerun dbt only when model SQL or schemas change.
- **Lightdash:** code-defined models, charts, and dashboards.

## Tech Stack

- **dlt:** [https://dlthub.com](https://dlthub.com) - extraction and loading.
- **DuckLake:** [https://ducklake.select](https://ducklake.select) - lakehouse
  format over Parquet with a SQLite catalog.
- **dbt:** [https://www.getdbt.com](https://www.getdbt.com) - transformations.
- **Lightdash:** [https://www.lightdash.com](https://www.lightdash.com) - BI.

## Prerequisites

- Python 3.11
- `make`
- Docker with Compose v2
- Node.js 20+ (runs the pinned Lightdash CLI through `npx`)
- An Orange Theory account

## Getting Started

1. **Set up the project**

   ```bash
   make setup
   ```

   This creates `.env` from `.env.example` and installs the Python
   dependencies. Edit `.env` and fill in `ORANGE_THEORY_EMAIL` and
   `ORANGE_THEORY_PASSWORD`.

2. **Load data**

   ```bash
   make run
   ```

   This extracts raw data with dlt, validates it, compacts DuckLake, and runs
   `dbt build` to refresh the views and tests.

   Use `make full-refresh` to drop and reload the raw tables. Add `--skip-dbt`
   to `otf_pipeline.py` to extract and validate raw data without the dbt step.

   Bookings are fetched for a rolling class-date window:
   `OTF_BOOKINGS_LOOKBACK_DAYS` (default 30) before the latest past class
   already loaded through `OTF_BOOKINGS_LOOKAHEAD_DAYS` (default 30) ahead.
   The bookings endpoint only filters on class start time, so this keeps normal
   runs small while still catching up after a long gap. Cancellations are
   included, and `bookings_current` keeps the latest booking per class.

3. **Start and configure Lightdash**

   ```bash
   make lightdash
   ```

   This starts Postgres, MinIO, and Lightdash, waits for health, creates the
   local admin, organization, project, and `otf` space, then deploys the
   semantic models, charts, and dashboard.

   Lightdash runs at [http://localhost:8080](http://localhost:8080). The local
   login is `local@lightdash.test` / `lightdash-local`. The generated
   `LIGHTDASH_API_KEY` and `LIGHTDASH_PROJECT` are written to `.env` so the
   later CLI commands work without another login.

   For later sessions, `make lightdash-up` starts the existing stack.

## Data Layout

```text
data/ducklake/
  catalog.sqlite   DuckLake catalog (SQLite)
  files/           Parquet data files
```

Both dlt and dbt attach this catalog. dlt writes the `raw` schema; dbt writes
the `marts` schema. Lightdash connects to the same catalog with catalog alias
`ducklake` and schema `marts`.

The catalog is local and single-writer. Running the pipeline while Lightdash is
querying can briefly block queries; for a local, single-user setup this is
acceptable.

### Full refresh

`--full-refresh` drops the raw tables and reloads them, starting bookings from
January 1 of the current year.

## Lightdash

```bash
make lightdash            # start the stack, initializing it if needed
make lightdash-down       # stop the stack
make lightdash-lint       # validate native YAML models, charts, and dashboards
make lightdash-deploy     # update models/explores
make lightdash-upload     # update charts/dashboards
make lightdash-reset      # destructive: remove Lightdash metadata and MinIO data
```

`make lightdash` is the go-to command: it starts Postgres, MinIO, and
Lightdash, then creates the admin/project/space if they do not exist and
deploys the current YAML. It is safe to run again. The older
`make lightdash-bootstrap` name is an alias for the same thing.

The project uses native Lightdash YAML (no dbt dependency) over the
`ducklake.marts.*` views. Dashboards cover training load, habits and coaching,
heart-rate zones, body composition, benchmarks and challenges, and class
replay. Run `make help` to see the short command list.

## Development

- `make full-refresh` drops and reloads the raw tables.
- `make lint` runs SQLFluff against the dbt project.
- `make format` runs Ruff over the Python code.
- `make test` runs the Python unit tests.
- `make precommit` runs the full pre-commit suite.
- `make compact` compacts DuckLake files and expires old snapshots.
- Install the hooks once with `.venv/bin/pre-commit install`.

## Changing the loader format

dlt is the extraction backbone, so exporting to another format is a destination
change rather than a rewrite. This project uses dlt's native DuckLake
destination configured in [helpers/ducklake.py](./helpers/ducklake.py) and
Parquet normalization in [.dlt/config.toml](./.dlt/config.toml). If you change
the destination, update the dbt source definitions in
[duck_dbt/models/sources.yml](./duck_dbt/models/sources.yml) to match.
