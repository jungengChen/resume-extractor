"""简历提取器测试。所有样本均为合成假数据。"""

from app.extractor import extract_text


def test_extract_text_reads_synthetic_pdf(synthetic_resume_pdf):
    text = extract_text(synthetic_resume_pdf)

    assert "测试用户" in text
    assert "13800138000" in text
    assert "test@example.com" in text
