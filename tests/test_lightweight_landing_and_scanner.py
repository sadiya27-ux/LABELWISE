from pathlib import Path

def test_static_guest_landing_is_identical_and_self_contained(client):
    page=client.get('/',base_url='https://labelwise.foodlabel-app.workers.dev')
    assert page.status_code==200
    assert page.data == Path('cloudflare/research/compute/guest-home.html').read_bytes()
    assert b'<script' not in page.data and b'<link rel="stylesheet"' not in page.data
    assert b'href="/login"' in page.data and b'href="/register"' in page.data
    assert len(page.data)<14000

def test_camera_controls_are_capability_gated(login_user):
    r=login_user.get('/analyzer/barcode')
    assert r.status_code==200
    assert b'id="barcode-torch" class="barcode-tool" aria-pressed="false" hidden' in r.data
    assert b'id="barcode-live-guide" class="barcode-live-guide" hidden' in r.data
    assert b'id="barcode-error"' in r.data
    assert b'Always check the original packaging' in r.data
