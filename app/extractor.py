"""从文本型 PDF 简历中提取结构化信息。纯规则实现，离线可用。"""

import re
from pathlib import Path
from typing import Optional

import pdfplumber
from pydantic import BaseModel


class ResumeInfo(BaseModel):
    """一份简历中提取到的个人信息。字段缺失为 None。"""

    name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    gender: Optional[str] = None
    age: Optional[int] = None
    location: Optional[str] = None
    work_years: Optional[str] = None
    school: Optional[str] = None
    skills: list[str] = []


def extract_text(pdf_path: str | Path) -> str:
    """逐页提取 PDF 文本并拼接；无文本层的页跳过。"""
    pages: list[str] = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                pages.append(text)
    return "\n".join(pages)


def _first_match(pattern: str, text: str, flags: int = 0) -> Optional[re.Match]:
    """返回第一个匹配，找不到返回 None。"""
    return re.search(pattern, text, flags)


def _labeled(text: str, label: str) -> str | None:
    """提取 '标签：值' 形式的值，兼容中英文冒号与值前空格。取第一次出现。

    同行若有多个标签（如 '现居地：深圳 工作年限：5+'），只取第一个值。
    """
    pattern = rf"{label}\s*[:：]\s*([^\n]+)"
    m = _first_match(pattern, text)
    if not m:
        return None
    value = m.group(1).strip()
    # 遇到下一个 " xxx：" 形式就截断
    value = re.split(r"\s+(?=[^\s:：]+\s*[:：])", value)[0].strip()
    return value or None


def extract_info(text: str) -> ResumeInfo:
    """从简历纯文本中提取联系信息。所有规则取第一次出现，失败返回 None。"""
    # 姓名：首个非空行，去掉"个人简历/简历"等标题词，压缩行内空白。
    # 只接受短行（<=12 字符）：长句或正文段落不是姓名，判为缺失。
    name = None
    for line in text.splitlines():
        line = re.sub(r"\s+", " ", line).strip()
        if not line:
            continue
        if line in ("个人简历", "简历", "个人简历表"):
            continue
        # 含标签结构的行不是姓名行
        if re.search(r"[:：]", line):
            continue
        if len(line) <= 12:
            name = line
        break

    # 电话：去掉空白后匹配 1[3-9] 开头的 11 位手机号
    compact = re.sub(r"\s", "", text)
    phone_match = re.search(r"1[3-9]\d{9}", compact)
    phone = phone_match.group(0) if phone_match else None

    # 邮箱
    email_match = _first_match(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    email = email_match.group(0).strip() if email_match else None

    gender = None
    g = _labeled(text, "性别")
    if g and g[0] in ("男", "女"):
        gender = g[0]

    age = None
    age_match = _first_match(r"年龄\s*[:：]\s*(\d{1,3})", text)
    if age_match:
        age = int(age_match.group(1))

    location = _labeled(text, "现居地")
    work_years = _labeled(text, "工作年限")

    return ResumeInfo(
        name=name,
        phone=phone,
        email=email,
        gender=gender,
        age=age,
        location=location,
        work_years=work_years,
    )
