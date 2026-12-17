"""从文本型 PDF 简历中提取结构化信息。纯规则实现，离线可用。"""

import re
from pathlib import Path
from typing import Optional

import pdfplumber
from pydantic import BaseModel

from .config import SKILL_ALIASES, SKILL_SECTION_TITLES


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
    note: Optional[str] = None

    def missing_fields(self) -> list[str]:
        """返回未提取到的字段名列表。"""
        fields = ("name", "phone", "email", "gender", "age", "location", "work_years")
        return [f for f in fields if getattr(self, f) is None]

    def to_json(self, pretty: bool = False) -> str:
        """导出为 JSON 字符串（ensure_ascii=False 保留中文）。"""
        return self.model_dump_json(indent=2 if pretty else None, ensure_ascii=False)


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
    school = _labeled(text, "毕业学校") or _labeled(text, "学校")

    return ResumeInfo(
        name=name,
        phone=phone,
        email=email,
        gender=gender,
        age=age,
        location=location,
        work_years=work_years,
        school=school,
        skills=extract_skills(text),
    )


def extract_skills(text: str) -> list[str]:
    """只在技能章节内扫描关键词，按首次出现位置排序、去重，输出规范词形。

    没有技能章节标题时返回空列表——正文里提到的技术词不算技能。
    """
    section = _skill_section(text)
    if not section:
        return []

    lower = section.lower()
    hits: list[tuple[int, str]] = []
    for canonical, aliases in SKILL_ALIASES.items():
        first_pos = None
        for alias in aliases:
            a = alias.lower()
            # 英文别名加词边界，避免 "go" 命中 "golang" 之外的单词片段；中文直接匹配
            pattern = rf"(?<![a-z0-9]){re.escape(a)}(?![a-z0-9])" if re.search(r"[a-z0-9]", a) else re.escape(a)
            m = re.search(pattern, lower)
            if m and (first_pos is None or m.start() < first_pos):
                first_pos = m.start()
        if first_pos is not None:
            hits.append((first_pos, canonical))

    hits.sort(key=lambda x: (x[0], x[1]))
    return [canonical for _, canonical in hits]


def _skill_section(text: str) -> str | None:
    """截取技能章节文本：从技能标题行起，到下一个章节标题行止。"""
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        stripped = line.strip()
        if any(title in stripped for title in SKILL_SECTION_TITLES) and len(stripped) <= 20:
            start = i + 1
            break
    if start is None:
        return None

    # 下一个章节标题：短行、无标点、看起来像标题（含"经历/教育/项目/评价/荣誉"等）
    end = len(lines)
    section_markers = ("经历", "教育", "项目", "评价", "荣誉", "获奖", "工作", "实习", "证书")
    for i in range(start, len(lines)):
        stripped = lines[i].strip()
        if not stripped:
            continue
        if len(stripped) <= 12 and any(marker in stripped for marker in section_markers) and ":" not in stripped and "：" not in stripped:
            end = i
            break
    return "\n".join(lines[start:end])


def extract(pdf_path: str | Path) -> ResumeInfo:
    """从 PDF 简历一步提取个人信息。空文本层（疑似扫描件）时降级返回空信息+提示。

    文件不存在或 PDF 损坏时抛出原始异常，由 CLI/Web 层转成友好错误。
    """
    text = extract_text(pdf_path)
    if not text.strip():
        return ResumeInfo(note="未能从 PDF 提取到文本，可能是扫描件或图片型 PDF，本工具仅支持文本型 PDF。")
    return extract_info(text)
