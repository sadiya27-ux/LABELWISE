"""Render the public, anonymous homepage used by the Cloudflare asset gateway."""
from pathlib import Path
from app import create_app

app=create_app(dict(TESTING=True,SECRET_KEY='build-fixture-key',SQLALCHEMY_DATABASE_URI='sqlite:///:memory:',SKIP_DB_MIGRATIONS=True))
response=app.test_client().get('/',base_url='https://labelwise.foodlabel-app.workers.dev')
assert response.status_code == 200
Path('cloudflare/research/compute/guest-home.html').write_bytes(response.data)
