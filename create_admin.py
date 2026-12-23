from getpass import getpass

from app import create_app, db
from app.models import User
print("Starting admin account setup...")

app = create_app()

print("Application initialized successfully!")

with app.app_context():

    name = input("Enter admin name: ").strip()
    email = input("Enter admin email: ").strip().lower()

    if not name or not email:
        raise SystemExit("Name and email are required.")

    if User.query.filter_by(email=email).first():
        raise SystemExit("An account with this email already exists.")

    password = getpass("Enter admin password: ")
    confirm_password = getpass("Confirm admin password: ")

    if len(password) < 8:
        raise SystemExit("Password must contain at least 8 characters.")

    if password != confirm_password:
        raise SystemExit("Passwords do not match.")

    admin = User(
        name=name,
        email=email,
        role="admin"
    )

    admin.set_password(password)

    db.session.add(admin)
    db.session.commit()

    print("Admin account created successfully!")