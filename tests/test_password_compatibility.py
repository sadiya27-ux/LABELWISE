import hashlib

from werkzeug.security import generate_password_hash

from app.services import password_service


def test_native_hash_stays_compatible():
    value = 'OriginalPassword!42'
    old_hash = generate_password_hash(value)
    assert password_service.verify_password_hash(old_hash, value)
    assert not password_service.verify_password_hash(old_hash, 'WrongPassword')
    fresh = password_service.create_password_hash(value)
    assert fresh.startswith('scrypt:32768:8:1$')
    assert password_service.verify_password_hash(fresh, value)


def test_missing_native_scrypt_uses_private_adapter(monkeypatch):
    calls = []
    fake_hash = 'scrypt:32768:8:1$example$' + 'a' * 128
    monkeypatch.delattr(hashlib, 'scrypt')
    def fake_service(payload):
        calls.append(payload['action'])
        if payload['action'] == 'create':
            return {'hash': fake_hash}
        return {'ok': payload['stored'] == fake_hash and payload['password'] == 'TestPassword!'}
    monkeypatch.setattr(password_service, '_auth_call', fake_service)
    assert password_service.create_password_hash('TestPassword!') == fake_hash
    assert password_service.verify_password_hash(fake_hash, 'TestPassword!')
    assert not password_service.verify_password_hash(fake_hash, 'wrong')
    assert calls == ['create', 'verify', 'verify']
