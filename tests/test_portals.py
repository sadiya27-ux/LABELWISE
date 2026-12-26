def test_user_nav_and_settings(login_user):
    for route in ["/", "/analyzer/", "/products/saved", "/analyzer/history", "/settings"]:
        r = login_user.get(route)
        assert r.status_code == 200, route
        assert b'class="portal-dock"' in r.data
    assert login_user.get('/admin/').status_code == 403

def test_admin_and_personal_navigation_are_separate(login_admin):
    r = login_admin.get('/admin/')
    assert r.status_code == 200
    assert b'admin-workspace-nav' in r.data and b'User portal' not in r.data
    assert b'class="portal-dock"' not in r.data
    for route in ['/', '/analyzer/', '/products/saved','/analyzer/history','/settings','/profile']:
        r = login_admin.get(route)
        assert r.status_code == 200, route
        assert b'class="portal-dock"' in r.data
        assert b'Admin dashboard' not in r.data and b'Admin workspace' not in r.data

def test_settings_requires_login(client):
    assert client.get('/settings').status_code == 302

def test_admin_search_does_not_leak_access(login_user):
    assert login_user.get('/admin/?q=Test').status_code == 403

def test_search_params_render(login_admin):
    r = login_admin.get('/admin/?q=Test')
    assert r.status_code == 200 and b'Search accounts' in r.data
    r = login_admin.get('/products/saved?q=Unmatched')
    assert r.status_code == 200 and b'No matching saved products.' in r.data

def test_product_search_scopes_owned_records(app, login_user, normal_user, admin_user):
    from app.extensions import db
    from app.models import FoodProduct
    with app.app_context():
        db.session.add_all([
            FoodProduct(user_id=normal_user, product_name='Sample Biscuit Own'),
            FoodProduct(user_id=admin_user, product_name='Sample Biscuit Private'),
            FoodProduct(user_id=normal_user, product_name='Unrelated Item'),
        ])
        db.session.commit()
    body=login_user.get('/products/saved?q=biscuit').data
    assert b'Sample Biscuit Own' in body
    assert b'Sample Biscuit Private' not in body
    assert b'Unrelated Item' not in body

def test_admin_cannot_open_another_accounts_history(app, login_admin, normal_user):
    from app.extensions import db
    from app.models import AnalysisHistory
    with app.app_context():
        a=AnalysisHistory(user_id=normal_user,input_method='image',original_input='Private fixture label',ocr_extracted_text='Private text',pdf_filename='fixture.pdf')
        db.session.add(a);db.session.commit();aid=a.analysis_id
    assert login_admin.get(f'/analyzer/history/{aid}').status_code==404
    assert login_admin.get('/analyzer/download/fixture.pdf').status_code==404

def test_history_search_is_owner_scoped(app, login_user, normal_user, admin_user):
    from app.extensions import db
    from app.models import AnalysisHistory
    with app.app_context():
        for uid,name in [(normal_user,'Biscuit Owned'),(admin_user,'Biscuit Foreign'),(normal_user,'Other Item')]:
            db.session.add(AnalysisHistory(user_id=uid,input_method='image',original_input=name,ocr_extracted_text='Label',pdf_filename=f'{uid}-{name}.pdf'))
        db.session.commit()
    body=login_user.get('/analyzer/history?q=Biscuit').data
    assert b'Biscuit Owned' in body and b'Biscuit Foreign' not in body and b'Other Item' not in body

def test_password_recovery_is_accessible_when_signed_in(login_admin):
    r = login_admin.get('/forgot-password')
    assert r.status_code == 200
