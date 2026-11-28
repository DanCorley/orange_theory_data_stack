# Rill prototype

A local-first alternative to the Lightdash stack. Rill Developer connects to the
DuckLake catalog as a live OLAP engine, so there is no ingestion step and no
serving copy.

## Run

```bash
make rill
```

Open [http://localhost:9009](http://localhost:9009). `make rill` writes
`rill/.env` with the absolute DuckLake paths and starts Rill.

Rill Developer is a single binary. Install it with the official script, or use
the pinned version this prototype was built against (v0.92.1):

```bash
curl https://rill.sh | sh
```

## Connection

`connectors/ducklake.yaml` attaches the SQLite catalog read-only:

```yaml
attach: "'ducklake:sqlite:{{ .env.OTF_DUCKLAKE_CATALOG }}' (DATA_PATH '{{ .env.OTF_DUCKLAKE_DATA }}')"
```

Rill exposes the catalog as the `catalog` database, so the metrics views read
`catalog.marts.<table>`.

## Dashboards

- `overview` — all booking measures and dimensions
- `training-load` — weekly volume, splats, calories, rolling 4-week splats
- `habits-coaching` — day, hour, coach, studio, class type, lead time
- `heart-rate-zones` — zone minutes and orange/red percentage
- `body-composition` — weight, body fat, lean mass, BMI by scan
- `benchmarks-challenges` — attempts and results by challenge
- `class-replay` — heart rate and equipment curves by minute of class

## Files

```text
rill.yaml                 project config, DuckLake as the default OLAP engine
connectors/ducklake.yaml  read-only DuckLake attach
metrics/                  one metrics view per mart
dashboards/               explore dashboards, one per theme
```

## Notes

- The metrics views over `bookings_current` filter canceled rows out of the
  splat and calorie measures, so totals match the dbt `performance_summaries`
  marts: 8,404 splats and 336,071 calories.
- `bookings_weekly` now excludes canceled classes, so the training-load
  dashboard counts actual training volume.
- The dashboard time series use the class instant; day/hour dimensions use the
  local class timestamp. `America/Chicago` is pinned on the time-based views.
- The DuckLake catalog is single-writer. Rill queries can briefly block a
  pipeline run and vice versa; acceptable for local, single-user use.
- Rill Developer has no authentication. Keep it on localhost.
