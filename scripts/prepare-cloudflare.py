"""Create isolated build directories. Never deploy or write account resources."""
import json
import os
import shutil
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out = root / ".cloudflare-build"
name = os.getenv("LABELWISE_WORKER_NAME", "labelwise")
zero_id = "00000000000000000000000000000000"
main = out / "main"
pdf = out / "pdf"
auth = out / "auth"
for directory in (main, pdf, auth):
    (directory / "src").mkdir(parents=True, exist_ok=True)

def copy_application():
    target = main / "src/app"
    shutil.copytree(root / "app", target, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("static", "__pycache__", "*.pyc",
                                                  "*.broken*", "*before_*.py"))
    static = main / "public/static"
    shutil.copytree(root / "app/static", static, dirs_exist_ok=True)
    shutil.copy2(root / "config.py", main / "src/config.py")
    shutil.copy2(root / "cloudflare/worker.py", main / "src/worker.py")
    shutil.copy2(root / "cloudflare/pyproject.toml", main / "pyproject.toml")
    shutil.copy2(root / "cloudflare/pdf/worker.py", pdf / "src/worker.py")
    shutil.copy2(root / "app/services/pdf_service.py", pdf / "src/pdf_service.py")
    shutil.copy2(root / "cloudflare/pdf/pyproject.toml", pdf / "pyproject.toml")
    shutil.copy2(root / "cloudflare/auth/worker.js", auth / "src/worker.js")

def config(directory, contents):
    (directory / "wrangler.jsonc").write_text(json.dumps(contents, indent=2) + "\n")

base = {"main": "src/worker.py", "compatibility_date": "2026-12-24",
        "compatibility_flags": ["python_workers"], "observability": {"enabled": True}}
copy_application()
config(main, {**base, "name": name, "workers_dev": True,
    "assets": {"directory": "public", "binding": "ASSETS"},
    "hyperdrive": [{"binding": "DATABASE", "id": os.getenv("LABELWISE_HYPERDRIVE_ID", zero_id)}],
    "kv_namespaces": [{"binding": "REPORTS", "id": os.getenv("LABELWISE_REPORTS_KV_ID", zero_id)}],
    "services": [{"binding": "PDF", "service": name + "-pdf"}, {"binding": "AUTH", "service": name + "-auth"}],
})
config(pdf, {**base, "name": name + "-pdf", "workers_dev": False, "preview_urls": False})
config(auth, {**base, "name": name + "-auth", "main": "src/worker.js", "compatibility_flags": ["nodejs_compat"], "workers_dev": False, "preview_urls": False})
print("Prepared local build directories. Configure real bindings before deploying.")
