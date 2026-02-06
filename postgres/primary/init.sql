-- Create replication user for streaming replication
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'replicator') THEN
    CREATE ROLE replicator WITH REPLICATION LOGIN PASSWORD 'replicator_password';
  END IF;
END$$;

-- enable pgcrypto for UUID generation (gen_random_uuid())
CREATE EXTENSION IF NOT EXISTS pgcrypto;
