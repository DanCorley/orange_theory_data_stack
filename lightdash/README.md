# Lightdash

This is the local Lightdash stack for the Orange Theory marts.

Lightdash reads the same DuckLake catalog that dlt and dbt write:

```text
dlt -> data/ducklake/raw -> dbt -> data/ducklake/marts -> Lightdash
```

There is no serving copy and no sync step. New dlt rows are visible to
Lightdash without rerunning dbt because the dbt marts are views.

## Local Stack

- Lightdash: [http://localhost:8080](http://localhost:8080)
- Local test login: `local@lightdash.test` / `lightdash-local`
- MinIO stores Lightdash's own query results only
- Postgres stores Lightdash metadata (users, projects, charts, dashboards)

## First Run

```bash
# Build raw tables and marts
make run

# Start and configure Lightdash
make lightdash
```

`make lightdash` starts Postgres, MinIO, and Lightdash, waits for health, then
creates:

- the local admin and organization
- the `Orange Theory` project with the DuckLake connection
- the `otf` space used by the chart and dashboard YAML
- a local API token, written to `.env` with the project UUID

It then runs `lightdash deploy` and `lightdash upload`, so the dashboard is
ready on the first run. The command is safe to run again; it reuses the admin,
project, and space and only updates deployed content.

For reference, the project connection is:

- Warehouse: **DuckDB -> DuckLake**
- Schema: `marts`
- Catalog alias: `ducklake`
- Catalog backend: **SQLite**, path `<repo>/data/ducklake/catalog.sqlite`
- Data path backend: **Local filesystem**, path `<repo>/data/ducklake/files`
- dbt project: **None / native Lightdash YAML**

The container mounts `data/ducklake` at the **same absolute path** it has on the
host, because DuckLake stores the data path in its catalog. The mount is
writable: the DuckLake extension opens the SQLite catalog read-write, so a
read-only mount fails with `unable to open database file`. If you move the
repository, update the project connection to the new absolute paths.

To start from a clean Lightdash database, run `make lightdash-reset` and then
`make lightdash` again. `lightdash-reset` removes the Postgres metadata and
MinIO volumes; it does not touch `data/ducklake`.

## Everyday Workflow

```bash
# start the stack, initializing it if needed
make lightdash

# after changing Lightdash model YAML
make lightdash-deploy

# after changing chart/dashboard YAML
make lightdash-upload

# validate all Lightdash YAML locally
make lightdash-lint
```

`make lightdash-deploy` and `make lightdash-upload` use the
`LIGHTDASH_URL`, `LIGHTDASH_API_KEY`, and `LIGHTDASH_PROJECT` values written to
`.env` by `make lightdash`. If you prefer an interactive login instead, run
`make lightdash-login`.

`lightdash deploy` only updates the semantic layer/explores. `lightdash upload`
updates charts and dashboards. Data changes in the DuckLake catalog are visible
on the next query without a deploy or sync.

## Files

```text
lightdash.config.yml     native Lightdash project config
models/                  semantic models over the DuckLake marts
charts/                  charts as YAML
dashboards/              dashboards as YAML
init-minio.sh            creates the local MinIO bucket
```

## Dashboards

- `orange-theory-overview` — starter overview
- `training-load` — volume, intensity, and consistency
- `habits-coaching` — days, times, coaches, studios, and booking habits
- `heart-rate-zones` — time in zone and heart-rate trends
- `body-composition` — InBody scan trends and changes
- `benchmarks-challenges` — benchmark PRs, attempts, and challenge results
- `class-replay` — average heart-rate and equipment curves by minute of class

## Notes

- The DuckLake catalog is single-writer. Pipeline runs can briefly block
  Lightdash queries; this is acceptable for a local, single-user setup.
- The compose stack uses a local development secret and MinIO credentials.
  Change `LIGHTDASH_SECRET`, `LIGHTDASH_DB_PASSWORD`, and the MinIO credentials
  before exposing it beyond localhost.
