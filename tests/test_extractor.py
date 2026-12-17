"""简历提取器测试。所有样本均为合成假数据。"""

from app.extractor import extract_info, extract_text


def test_extract_text_reads_synthetic_pdf(synthetic_resume_pdf):
    text = extract_text(synthetic_resume_pdf)

    assert "测试用户" in text
    assert "13800138000" in text
    assert "test@example.com" in text


def test_extract_info_gets_all_contact_fields(sample_text):
    info = extract_info(sample_text)

    assert info.name == "测试用户"
    assert info.phone == "13800138000"
    assert info.email == "test@example.com"
    assert info.gender == "男"
    assert info.age == 28
    assert info.location == "深圳"
    assert info.work_years == "5+"


def test_extract_info_handles_halfwidth_colon_and_spaces():
    text = "姓名:  李 四 \n电话: 139 0013 9000\n邮箱: test2@example.com\n性别: 女\n年龄: 30"

    info = extract_info(text)

    assert info.phone == "13900139000"
    assert info.email == "test2@example.com"
    assert info.gender == "女"
    assert info.age == 30


def test_extract_info_missing_fields_are_none():
    info = extract_info("一段没有任何联系方式的文字")

    assert info.name is None
    assert info.phone is None
    assert info.email is None
    assert info.gender is None
    assert info.age is None


def test_extract_info_repeated_field_takes_first():
    text = "电话：13800138000\n电话：13900139000"

    info = extract_info(text)

    assert info.phone == "13800138000"
