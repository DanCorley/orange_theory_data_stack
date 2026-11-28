#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ -x "$ROOT/.venv/bin/sqlfluff" ]]; then
  SQLFLUFF="$ROOT/.venv/bin/sqlfluff"
  PYTHON="$ROOT/.venv/bin/python"
else
  SQLFLUFF="sqlfluff"
  PYTHON="python"
fi

export OTF_DUCKLAKE_CATALOG="${OTF_DUCKLAKE_CATALOG:-$ROOT/data/ducklake/catalog.sqlite}"
export OTF_DUCKLAKE_DATA="${OTF_DUCKLAKE_DATA:-$ROOT/data/ducklake/files}"
mkdir -p "$(dirname "$OTF_DUCKLAKE_CATALOG")" "$OTF_DUCKLAKE_DATA"
"$PYTHON" - <<'PY'
import os
import duckdb

catalog = os.environ["OTF_DUCKLAKE_CATALOG"]
data = os.environ["OTF_DUCKLAKE_DATA"]
con = duckdb.connect()
con.execute("INSTALL ducklake; LOAD ducklake;")
con.execute(
    f"ATTACH 'ducklake:sqlite:{catalog}' AS ducklake (DATA_PATH '{data}')"
)
con.close()
PY

exec "$SQLFLUFF" lint --config "$ROOT/duck_dbt/.sqlfluff" "$ROOT/duck_dbt"
