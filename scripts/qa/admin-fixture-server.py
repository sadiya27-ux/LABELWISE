import tempfile
from pathlib import Path
from app import create_app
from app.extensions import db
from app.models import User,Ingredient
fixture_dir=tempfile.TemporaryDirectory(prefix='labelwise-admin-fixture-')
db_path=Path(fixture_dir.name)/'fixture.db'
app=create_app(dict(TESTING=True,SECRET_KEY='local-synthetic-key',SQLALCHEMY_DATABASE_URI=f'sqlite:///{db_path}',SQLALCHEMY_TRACK_MODIFICATIONS=False,WTF_CSRF_ENABLED=True,SKIP_DB_MIGRATIONS=True,MAIL_SUPPRESS_SEND=True,ADMIN_HOST='localhost',CUSTOMER_HOST='127.0.0.1',SESSION_COOKIE_SECURE=False))
with app.app_context():
 db.create_all()
 for name,email,role in [('Demo Admin','admin@example.com','admin'),('Demo Customer','customer@example.com','user')]:
  u=User(name=name,email=email,role=role,email_verified=True);u.set_password('FixturePass123!');db.session.add(u)
 db.session.add(Ingredient(ingredient_name='Sample starch',description='Sample ingredient for UI test',food_purpose='Thickening',data_status='starter'))
 db.session.commit()
app.run(host='127.0.0.1',port=8765,debug=False,use_reloader=False)
