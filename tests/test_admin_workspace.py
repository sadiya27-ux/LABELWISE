def test_admin_sections_are_distinct(login_admin, normal_user):
    paths = {
        'overview': ('/admin/', b'At a glance'),
        'accounts': ('/admin/?section=accounts', b'Registered users and their saved scan counts.'),
        'catalog': ('/admin/?section=catalog', b'Reference data'),
        'quality': ('/admin/?section=quality', b'Record completeness'),
    }
    for section, (path, content) in paths.items():
        page = login_admin.get(path)
        assert page.status_code == 200 and content in page.data
        assert f'data-admin-section="{section}"'.encode() in page.data
        assert page.data.count(b'aria-current="page"') == 1
        assert (b'user_test@example.com' in page.data) == (section == 'accounts')
    assert b'registered-users' not in login_admin.get('/admin/').data.split(b'<main')[1].split(b'</main>')[0]
    assert login_admin.get('/admin/?section=not-real').status_code == 404


def test_account_search_and_catalog_access(login_admin, normal_user):
    result = login_admin.get('/admin/?q=Test+User')
    assert result.status_code == 200 and b'user_test@example.com' in result.data
    assert b'data-admin-section="accounts"' in result.data
    result = login_admin.get('/admin/?section=accounts&q=nonexistent')
    assert b'No matching accounts' in result.data
    for path in ('/admin/ingredients','/admin/aliases','/admin/allergens','/admin/ingredient-allergens'):
        page = login_admin.get(path)
        assert page.status_code == 200
        assert b'data-workspace-tab="catalog"' in page.data and b'aria-current="page"' in page.data


def test_all_new_sections_reject_customer(login_user):
    for section in ('accounts','catalog','quality'):
        assert login_user.get('/admin/?section='+section).status_code == 403


def test_theme_uses_real_sun_and_moon_svgs(login_admin):
    for path in ('/admin/','/admin/settings'):
        page = login_admin.get(path)
        assert b'class="mode-sun"' in page.data and b'class="mode-moon"' in page.data
        assert b"b.querySelector('span').textContent" not in page.data
