"""Web 接口测试：上传 PDF、提取结果、文件校验。"""

from fastapi.testclient import TestClient

from web.app import app

client = TestClient(app)


def test_home_page_has_upload_form(synthetic_resume_pdf):
    response = client.get("/")

    assert response.status_code == 200
    assert "上传" in response.text
    assert "pdf" in response.text.lower()


def test_extract_uploaded_pdf_returns_info(synthetic_resume_pdf):
    with open(synthetic_resume_pdf, "rb") as f:
        response = client.post(
            "/extract",
            files={"file": ("resume.pdf", f, "application/pdf")},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "测试用户"
    assert data["phone"] == "13800138000"
    assert "Python" in data["skills"]
    assert "text_preview" in data


def test_extract_rejects_non_pdf():
    response = client.post(
        "/extract",
        files={"file": ("note.txt", b"not a pdf", "text/plain")},
    )

    assert response.status_code == 400
    assert "PDF" in response.json()["detail"]
