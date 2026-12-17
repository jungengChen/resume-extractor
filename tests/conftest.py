"""合成测试夹具：全部使用虚构信息，绝不包含真实简历数据。"""

import pytest
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont

# 虚构简历文本。字段值固定，供各提取器测试断言。
SAMPLE_RESUME_TEXT = """测试用户
电话：13800138000 邮箱：test@example.com
性别：男 年龄：28
现居地：深圳 工作年限：5+
专业技能
- 后端开发：熟练使用 Python 及 FastAPI 框架，掌握 SQLAlchemy、Pydantic。
- 缓存与中间件：熟悉 Redis 缓存、Celery 异步任务，了解 RabbitMQ。
- 数据存储：掌握 PostgreSQL/MySQL/SQLite，能基于 Alembic 迁移。
"""


@pytest.fixture
def sample_text():
    return SAMPLE_RESUME_TEXT


@pytest.fixture
def synthetic_resume_pdf(tmp_path):
    """用 reportlab 生成含中文的 PDF（STSong-Light 字体），返回路径字符串。"""
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    path = tmp_path / "synthetic_resume.pdf"
    c = canvas.Canvas(str(path))
    c.setFont("STSong-Light", 12)
    y = 780
    for line in SAMPLE_RESUME_TEXT.rstrip("\n").split("\n"):
        c.drawString(50, y, line)
        y -= 22
    c.save()
    return str(path)
