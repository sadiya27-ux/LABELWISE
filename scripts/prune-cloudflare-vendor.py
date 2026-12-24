"""Trim build-only SQLAlchemy modules and unused DNS resolver from main bundle."""
from pathlib import Path
import shutil

vendor = Path(__file__).resolve().parents[1] / ".cloudflare-build/main/python_modules"
if not (vendor / "sqlalchemy").is_dir():
    raise SystemExit("Run pywrangler sync for the main build first.")
# The application uses only the PostgreSQL and SQLite dialects. WTForms'
# Email validator checks syntax, not DNS deliverability (its existing default).
for path in ("sqlalchemy/testing", "sqlalchemy/dialects/mysql",
             "sqlalchemy/dialects/mssql", "sqlalchemy/dialects/oracle", "dns"):
    shutil.rmtree(vendor / path, ignore_errors=True)
print("Pruned non-runtime modules from the isolated Worker build.")
