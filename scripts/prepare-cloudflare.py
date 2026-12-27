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
auth_compute = out / "auth-compute"
use_compute = os.getenv("LABELWISE_CPU_OBJECTS") == "1"
for directory in (main, pdf, auth, *((auth_compute,) if use_compute else ())):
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
    if use_compute:
        shutil.copy2(root / "cloudflare/auth/worker.js", auth_compute / "src/worker.js")
        shutil.copy2(root / "cloudflare/auth/compute.js", auth_compute / "src/compute.js")

def config(directory, contents):
    (directory / "wrangler.jsonc").write_text(json.dumps(contents, indent=2) + "\n")

base = {"main": "src/worker.py", "compatibility_date": "2026-12-24",
        "compatibility_flags": ["python_workers"], "observability": {"enabled": True}}
copy_application()
main_config = {**base, "name": name, "workers_dev": True,
    "assets": {"directory": "public", "binding": "ASSETS"},
    "hyperdrive": [{"binding": "DATABASE", "id": os.getenv("LABELWISE_HYPERDRIVE_ID", zero_id)}],
    "kv_namespaces": [{"binding": "REPORTS", "id": os.getenv("LABELWISE_REPORTS_KV_ID", zero_id)}],
    "services": [{"binding": "PDF", "service": name + "-pdf"}, {"binding": "AUTH", "service": name + "-auth"}],
}
# Opt-in only for isolated staging; adding a Durable Object class requires
# an explicit migration, not an implicit production deployment.
if use_compute:
    main_config["vars"] = {"COMPUTE_ENABLED": "1"}
    main_config["durable_objects"] = {"bindings": [{"name": "APP_COMPUTE", "class_name": "ApplicationCompute"}]}
    main_config["migrations"] = [{"tag": "compute-v1", "new_sqlite_classes": ["ApplicationCompute"]}]
    main_config["ratelimits"] = [{"name": "AUTH_RATE", "namespace_id": "637201", "simple": {"limit": 30, "period": 60}}]
    main_config["services"][1]["service"] = name + "-auth-compute"
config(main, main_config)
config(pdf, {**base, "name": name + "-pdf", "workers_dev": False, "preview_urls": False})
config(auth, {**base, "name": name + "-auth", "main": "src/worker.js", "compatibility_flags": ["nodejs_compat"], "workers_dev": False, "preview_urls": False})
if use_compute:
    config(auth_compute, {**base, "name": name + "-auth-compute", "main": "src/compute.js",
        "compatibility_flags": ["nodejs_compat"], "workers_dev": False, "preview_urls": False,
        "durable_objects": {"bindings": [{"name": "PASSWORD_COMPUTE", "class_name": "PasswordCompute"}]},
        "migrations": [{"tag": "v1", "new_sqlite_classes": ["PasswordCompute"]}]})
print("Prepared local build directories. Configure real bindings before deploying.")
