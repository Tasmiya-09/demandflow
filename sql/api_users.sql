-- Read-only identities used by the FastAPI backend (least privilege).
-- Replace CHANGE_ME with a real password before running.
-- Never commit real passwords; they belong in backend/.env.

-- PostgreSQL: run in the demandflow database as a superuser.
CREATE ROLE api_reader WITH LOGIN PASSWORD 'CHANGE_ME';
GRANT CONNECT ON DATABASE demandflow TO api_reader;
GRANT USAGE ON SCHEMA public TO api_reader;
GRANT SELECT ON sales, products TO api_reader;

-- ClickHouse: run in clickhouse-client as the default user.
-- CREATE USER api_reader IDENTIFIED BY 'CHANGE_ME';
-- GRANT SELECT ON demandflow_analytics.* TO api_reader;

-- Airflow: run in PowerShell from the project root (prompts for a password).
-- docker compose exec airflow-apiserver airflow users create --username api_viewer --firstname API --lastname Viewer --email api_viewer@example.com --role Viewer
-- PostgreSQL pipeline role: run in the demandflow database as a superuser.
CREATE ROLE etl_reader WITH LOGIN PASSWORD 'CHANGE_ME';
GRANT CONNECT ON DATABASE demandflow TO etl_reader;
GRANT USAGE ON SCHEMA public TO etl_reader;
GRANT SELECT ON sales TO etl_reader;
