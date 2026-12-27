"""Bound, read-only account lookup for the Cloudflare login request."""
from dataclasses import dataclass

from flask_login import UserMixin
from werkzeug.exceptions import ServiceUnavailable

from app.services.password_service import verify_password_hash


@dataclass
class LoginAccount(UserMixin):
    user_id: int
    password_hash: str
    email_verified: bool
    name: str = ""
    email: str = ""
    role: str = "user"

    def get_id(self):
        return str(self.user_id)

    def check_password(self, password):
        return verify_password_hash(self.password_hash, password)


def lookup_worker_login(email, env, connect=None):
    """Read only fields needed for login, without first-query ORM setup."""
    connection = None
    try:
        if connect is None:
            from pg8000 import dbapi
            connect = dbapi.connect
        hd = env.DATABASE
        connection = connect(
            user=str(hd.user), password=str(hd.password), host=str(hd.host),
            port=int(hd.port), database=str(hd.database), ssl_context=False,
            timeout=8,
        )
        cursor = connection.cursor()
        cursor.execute("SET TRANSACTION READ ONLY")
        cursor.execute(
            "SELECT user_id,password_hash,email_verified,name,email,role FROM users WHERE email=%s",
            (email,),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return LoginAccount(int(row[0]), str(row[1]), row[2] is True, str(row[3]), str(row[4]), str(row[5]))
    except Exception:
        raise ServiceUnavailable("Login is temporarily unavailable. Please try again.") from None
    finally:
        if connection is not None:
            try:
                connection.rollback()
            except Exception:
                pass
            try:
                connection.close()
            except Exception:
                pass
