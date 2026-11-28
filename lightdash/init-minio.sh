#!/bin/sh
set -e

minio server /data --console-address ":9001" &
MINIO_PID=$!

until mc alias set local http://localhost:9000 "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD" 2>/dev/null; do
  sleep 1
done

IFS=','
for bucket in $MINIO_DEFAULT_BUCKETS; do
  if [ -n "$bucket" ]; then
    mc mb --ignore-existing "local/$bucket"
  fi
done

wait "$MINIO_PID"
