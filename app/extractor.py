"""从文本型 PDF 简历中提取结构化信息。纯规则实现，离线可用。"""

from pathlib import Path

import pdfplumber


def extract_text(pdf_path: str | Path) -> str:
    """逐页提取 PDF 文本并拼接；无文本层的页跳过。"""
    pages: list[str] = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                pages.append(text)
    return "\n".join(pages)
