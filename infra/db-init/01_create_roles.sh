#!/usr/bin/env bash
set -euo pipefail

# These come from docker-compose env (or default values).
: "${POSTGRES_DB:=bookrec}"
: "${BOOKREC_APP_PASS:=bookrec_app_pw}"
: "${BOOKREC_MIGR_PASS:=bookrec_migr_pw}"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<SQL
DO \$\$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'bookrec_migr') THEN
    CREATE ROLE bookrec_migr LOGIN PASSWORD '${BOOKREC_MIGR_PASS}';
  END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'bookrec_app') THEN
    CREATE ROLE bookrec_app  LOGIN PASSWORD '${BOOKREC_APP_PASS}';
  END IF;
END\$\$;

-- Make the migration role own the DB & schema
ALTER DATABASE ${POSTGRES_DB} OWNER TO bookrec_migr;
ALTER SCHEMA public OWNER TO bookrec_migr;

-- Migration role should be able to create/alter in public schema
GRANT ALL ON SCHEMA public TO bookrec_migr;

-- App role gets usage/connect
GRANT CONNECT ON DATABASE ${POSTGRES_DB} TO bookrec_app;
GRANT USAGE   ON SCHEMA public        TO bookrec_app;

-- DEFAULT privileges for *objects created by bookrec_migr* going forward:
ALTER DEFAULT PRIVILEGES FOR ROLE bookrec_migr IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO bookrec_app;
ALTER DEFAULT PRIVILEGES FOR ROLE bookrec_migr IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO bookrec_app;
SQL
