from pathlib import Path

from app.extensions import db
from app.models import AnalysisHistory


def create_analysis(user_id, pdf_filename=None):
    analysis = AnalysisHistory(
        user_id=user_id,
        input_method="image",
        original_input="Test Food Product",
        ocr_extracted_text="Ingredients: Wheat Flour, Sugar.",
        declared_contains="Wheat",
        declared_may_contain="Peanuts",


        pdf_filename=pdf_filename,
    )

    db.session.add(analysis)
    db.session.commit()

    return analysis.analysis_id


def test_history_requires_login(client):
    response = client.get("/analyzer/history")

    assert response.status_code == 302


def test_admin_can_access_own_user_history(login_admin):
    response = login_admin.get("/analyzer/history")

    assert response.status_code == 200


def test_history_only_shows_logged_in_users_records(
    app, login_user, normal_user, admin_user
):
    with app.app_context():
        create_analysis(normal_user)
        create_analysis(admin_user)

    response = login_user.get("/analyzer/history")

    assert response.status_code == 200
    assert b"Test Food Product" in response.data
    assert response.data.count(b"Test Food Product") == 2


def test_user_cannot_view_another_users_analysis(
    app, login_user, admin_user
):
    with app.app_context():
        analysis_id = create_analysis(admin_user)

    response = login_user.get(
        f"/analyzer/history/{analysis_id}"
    )

    assert response.status_code == 404


def test_user_cannot_download_another_users_pdf(
    app, login_user, admin_user
):
    with app.app_context():
        create_analysis(
            admin_user,
            pdf_filename="other_user_report.pdf"
        )

    response = login_user.get(
        "/analyzer/download/other_user_report.pdf"
    )

    assert response.status_code == 404


def test_user_can_download_own_pdf(
    app, login_user, normal_user, monkeypatch, tmp_path
):
    monkeypatch.setattr(app, "instance_path", str(tmp_path))

    report_folder = Path(tmp_path) / "reports"
    monkeypatch.setitem(
    app.config,
    "REPORT_FOLDER",
    str(report_folder)
)
    report_folder.mkdir(parents=True)

    pdf_content = b"%PDF-1.4 test report"
    (report_folder / "my_report.pdf").write_bytes(pdf_content)

    with app.app_context():
        create_analysis(
            normal_user,
            pdf_filename="my_report.pdf"
        )

    response = login_user.get(
        "/analyzer/download/my_report.pdf"
    )

    assert response.status_code == 200
    assert response.data == pdf_content
    assert response.headers["Content-Type"] == "application/pdf"


def test_download_rejects_non_pdf_filename(login_user):
    response = login_user.get(
        "/analyzer/download/report.txt"
    )

    assert response.status_code == 404


def test_download_returns_404_when_pdf_file_is_missing(
    app, login_user, normal_user, monkeypatch, tmp_path
):
    monkeypatch.setattr(app, "instance_path", str(tmp_path))

    with app.app_context():
        create_analysis(
            normal_user,
            pdf_filename="missing_report.pdf"
        )

    response = login_user.get(
        "/analyzer/download/missing_report.pdf"
    )

    assert response.status_code == 404


def test_history_has_bounded_pages_and_does_not_leak_foreign_records(app, login_user, normal_user, admin_user):
    with app.app_context():
        for i in range(26):
            db.session.add(AnalysisHistory(user_id=normal_user, input_method="image", original_input=f"OWN-{i:02d}", ocr_extracted_text="Ingredients: Sugar."))
        db.session.add(AnalysisHistory(user_id=admin_user, input_method="image", original_input="FOREIGN-PRIVATE", ocr_extracted_text="Ingredients: Wheat."))
        db.session.commit()
    first = login_user.get("/analyzer/history?page=1")
    second = login_user.get("/analyzer/history?page=2")
    invalid = login_user.get("/analyzer/history?page=999999999")
    assert first.status_code == second.status_code == invalid.status_code == 200
    assert b"Page 1 of 2" in first.data and b"Page 2 of 2" in second.data
    assert b"OWN-25" in first.data and b"OWN-00" not in first.data
    assert b"OWN-00" in second.data and b"OWN-25" not in second.data
    assert b"FOREIGN-PRIVATE" not in first.data + second.data
    assert b"Page 1 of 2" in invalid.data


def test_owned_kv_report_has_private_download_headers(app, login_user, normal_user, monkeypatch):
    app.config["REPORTS_KV"] = True
    payload = b"%PDF-1.4 synthetic owned report"
    calls = []
    def load(filename):
        calls.append(filename)
        return payload
    monkeypatch.setattr("app.routes.analyzer.load_report", load)
    create_analysis(normal_user, pdf_filename="owned_kv.pdf")
    response = login_user.get("/analyzer/download/owned_kv.pdf")
    assert response.status_code == 200
    assert response.data == payload
    assert calls == ["owned_kv.pdf"]
    assert "private" in response.headers["Cache-Control"]
    assert "no-store" in response.headers["Cache-Control"]
    assert "noindex" in response.headers["X-Robots-Tag"]


def test_missing_legacy_kv_report_does_not_fall_back_to_unverified_storage(
    app, login_user, normal_user, monkeypatch, tmp_path
):
    app.config.update(REPORTS_KV=True, REPORT_FOLDER=str(tmp_path))
    (tmp_path / "legacy_report.pdf").write_bytes(b"%PDF-1.4 synthetic old local bytes")
    create_analysis(normal_user, pdf_filename="legacy_report.pdf")
    monkeypatch.setattr("app.routes.analyzer.load_report", lambda filename: None)
    response = login_user.get("/analyzer/download/legacy_report.pdf")
    assert response.status_code == 404
    assert b"synthetic old local bytes" not in response.data
    assert b"PDF report unavailable" in response.data
    assert b"View saved analysis" in response.data


def test_foreign_kv_report_never_reaches_storage(app, login_user, admin_user, monkeypatch):
    app.config["REPORTS_KV"] = True
    create_analysis(admin_user, pdf_filename="foreign_kv.pdf")
    def must_not_read(filename):
        raise AssertionError("Foreign report storage was accessed")
    monkeypatch.setattr("app.routes.analyzer.load_report", must_not_read)
    response = login_user.get("/analyzer/download/foreign_kv.pdf")
    assert response.status_code == 404
