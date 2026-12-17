"""简历提取器测试。所有样本均为合成假数据。"""

import json

from app.extractor import ResumeInfo, extract_info, extract_text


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


def test_extract_info_finds_skills_in_skills_section(sample_text):
    info = extract_info(sample_text)

    # 大小写混写均识别，输出用规范词形；按出现顺序去重
    assert "Python" in info.skills
    assert "FastAPI" in info.skills
    assert "Redis" in info.skills
    assert "PostgreSQL" in info.skills
    assert len(info.skills) == len(set(info.skills))


def test_skills_case_insensitive_and_canonical():
    text = "专业技能\n熟悉 redis 与 REDIS 缓存，会用 python 和 Python。"

    info = extract_info(text)

    assert info.skills.count("Redis") == 1
    assert info.skills.count("Python") == 1


def test_skills_outside_section_not_captured():
    # Python 出现在非技能段落，不应被当作技能抓走
    text = "测试用户\n自我评价\n我用 Python 写过很多项目，热爱编程。"

    info = extract_info(text)

    assert "Python" not in info.skills


def test_missing_fields_lists_empty_fields():
    info = extract_info("测试用户\n电话：13800138000")

    missing = info.missing_fields()

    assert "email" in missing
    assert "gender" in missing
    assert "phone" not in missing
    assert "name" not in missing


def test_to_json_is_valid_json():
    info = extract_info("测试用户\n电话：13800138000")

    data = json.loads(info.to_json(pretty=True))

    assert data["name"] == "测试用户"
    assert data["phone"] == "13800138000"
    assert isinstance(data["skills"], list)


def test_extract_end_to_end_from_pdf(synthetic_resume_pdf):
    from app.extractor import extract

    info = extract(synthetic_resume_pdf)

    assert info.name == "测试用户"
    assert info.phone == "13800138000"
    assert "Python" in info.skills


def test_extract_blank_pdf_signals_scanned_document(tmp_path):
    from reportlab.pdfgen import canvas

    from app.extractor import extract

    blank = tmp_path / "blank.pdf"
    c = canvas.Canvas(str(blank))
    c.showPage()  # 空白页，无文本层
    c.save()

    info = extract(str(blank))

    assert info.missing_fields()  # 全部字段缺失
    assert info.note is not None and "扫描件" in info.note
