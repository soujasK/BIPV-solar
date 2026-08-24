-- Runs automatically on first container start via
-- docker-entrypoint-initdb.d. Alembic migrations (run by the backend
-- container's entrypoint) also issue CREATE EXTENSION IF NOT EXISTS
-- postgis, so this is a defensive duplicate that costs nothing and lets
-- the database be usable even if migrations are skipped.
CREATE EXTENSION IF NOT EXISTS postgis;
