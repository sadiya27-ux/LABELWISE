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


def test_admin_cannot_access_user_history(login_admin):
    response = login_admin.get("/analyzer/history")

    assert response.status_code == 403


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
