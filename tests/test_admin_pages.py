
import pytest


@pytest.mark.parametrize(
    "url",
    [
        "/admin/ingredients",
        "/admin/aliases",
        "/admin/allergens",
        "/admin/ingredient-allergens",
    ],
)
def test_admin_management_pages_load(login_admin, url):
    response = login_admin.get(url)

    assert response.status_code == 200
