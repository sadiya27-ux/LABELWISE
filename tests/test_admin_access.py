
def test_admin_dashboard_requires_login(client):
    response = client.get("/admin/")

    assert response.status_code in (302, 401)


def test_normal_user_cannot_access_admin_dashboard(login_user):
    response = login_user.get("/admin/")

    assert response.status_code == 403


def test_admin_can_access_admin_dashboard(login_admin):
    response = login_admin.get("/admin/")

    assert response.status_code == 200
