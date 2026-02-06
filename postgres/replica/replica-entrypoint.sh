#!/usr/bin/env bash
set -euo pipefail

PRIMARY_HOST="${PRIMARY_HOST:-primary}"
PRIMARY_PORT="${PRIMARY_PORT:-5432}"
REPL_USER="${REPL_USER:-replicator}"
REPL_PASSWORD="${REPL_PASSWORD:-replicator_password}"
PGDATA="${PGDATA:-/var/lib/postgresql/data}"

echo "Replica bootstrap starting..."
echo "Primary: ${PRIMARY_HOST}:${PRIMARY_PORT}, repl user: ${REPL_USER}"
echo "PGDATA: ${PGDATA}"

# Export password for pg_basebackup / pg_isready
export PGPASSWORD="${REPL_PASSWORD}"

# Wait for primary to accept connections
until pg_isready -h "${PRIMARY_HOST}" -p "${PRIMARY_PORT}" -U "${REPL_USER}" -d replication >/dev/null 2>&1; do
  echo "Waiting for primary to be ready..."
  sleep 1
done

# If PGDATA is empty (no PG_VERSION), initialize from primary
if [ ! -s "${PGDATA}/PG_VERSION" ]; then
  echo "PGDATA is empty. Running base backup from primary..."

  rm -rf "${PGDATA:?}/"*

  # -R writes the standby config (primary_conninfo) automatically
  # --wal-method=stream ensures WAL is streamed during the backup
  pg_basebackup \
    -h "${PRIMARY_HOST}" \
    -p "${PRIMARY_PORT}" \
    -U "${REPL_USER}" \
    -D "${PGDATA}" \
    -Fp -Xs -P -R \
    --wal-method=stream

  echo "Base backup completed."
  chown -R postgres:postgres "${PGDATA}"
  chmod 0700 "${PGDATA}"


else
  echo "PGDATA already initialized. Skipping base backup."
fi

unset PGPASSWORD

echo "Starting postgres as replica..."
exec gosu postgres postgres -c config_file=/etc/postgresql/postgresql.conf
