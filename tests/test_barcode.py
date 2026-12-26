from unittest.mock import Mock
from app.services.barcode_service import valid_gtin, sanitize, LookupUnavailable
from app.routes import barcode
import pytest

@pytest.mark.parametrize("code", ["4006381333931","036000291452","96385074","00036000291452"])
def test_valid(code):
    assert valid_gtin(code)

@pytest.mark.parametrize("code", ["4006381333932","1","00036x291452","https://bad","4006381-333931"])
def test_invalid(code):
    assert not valid_gtin(code)

def test_product_sanitization():
    p=sanitize({"status":1,"code":"4006381333931","product":{"product_name":"Example","allergens":None,"ingredients_text":"Sugar"}}, "4006381333931")
    assert p["name"]=="Example" and p["allergens"]=="" and p["ingredients"]=="Sugar"
    assert sanitize({"status":0},"4006381333931") is None
    with pytest.raises(LookupUnavailable):
        sanitize({"status":1,"code":"123","product":{}},"4006381333931")

def test_logged_out_redirect(client):
    assert client.get("/analyzer/barcode").status_code == 302

def test_authenticated_lookup(login_user, monkeypatch):
    m=Mock(return_value={"name":"<b>Product</b>","brands":"","quantity":"","allergens":"","ingredients":""})
    monkeypatch.setattr(barcode,"lookup",m)
    res=login_user.post("/analyzer/barcode",data={"code":"4006381333931"})
    assert res.status_code==200
    assert b"&lt;b&gt;Product&lt;/b&gt;" in res.data
    assert b"No allergen information available" in res.data and b"Always check" in res.data
    m.assert_called_once_with("4006381333931",worker=False)
    assert login_user.post("/analyzer/barcode",data={"code":"4006381333931"}).status_code==429

def test_invalid_no_request(login_user,monkeypatch):
    m=Mock()
    monkeypatch.setattr(barcode,"lookup",m)
    assert login_user.post("/analyzer/barcode",data={"code":"4006381333932"}).status_code==400
    m.assert_not_called()

def test_not_found(login_user,monkeypatch):
    monkeypatch.setattr(barcode,"lookup",Mock(return_value=None))
    res=login_user.post("/analyzer/barcode",data={"code":"4006381333931"})
    assert res.status_code==200 and b"No match" in res.data

def test_provider_down(login_user,monkeypatch):
    monkeypatch.setattr(barcode,"lookup",Mock(side_effect=LookupUnavailable))
    res=login_user.post("/analyzer/barcode",data={"code":"4006381333931"})
    assert res.status_code==503 and b"temporarily unavailable" in res.data
