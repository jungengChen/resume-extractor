# 简历信息提取器（resume-extractor）设计文档

日期：2026-12-18

## 意图

用户要一个"从 PDF 简历提取用户信息"的工具，延续前两个项目（readlog-api、videoclarity）的风格：放到 GitHub 给面试官看，必须 clone 下来能跑、代码讲得清。用户是 Python 初学者，能读懂代码但写不出，因此技术选型必须克制——不引入看不懂的重型依赖。

## 目标

- 输入一份中文 PDF 简历，输出结构化个人信息（JSON）
- 提取字段：姓名、电话、邮箱、性别、年龄、现居地/毕业学校、工作年限、技能关键词
- 提供命令行和网页两种用法
- 离线可跑、零外部服务、自动化测试覆盖
- 让面试官 1 分钟内能上手，且能讲清每个技术点

## 非目标

- 不做 OCR（扫描件/图片型 PDF 不支持，只处理文本型 PDF）
- 不接大模型 API（需 key、联网、讲不清原理，面试减分）
- 不提取完整工作经历时间线（解析难度陡增，超出范围）
- 不处理英文简历的复杂排版

## 约束

- Python 3.13，无 GPU，网络不稳（GitHub 直连不通、PyPI 可用）
- 唯一第三方解析依赖：pdfplumber（纯 Python，含依赖约几 MB，能提中文）
- Web 层复用已装过的 FastAPI 技术栈（用户熟悉）
- 隐私红线：**绝不把用户的真实简历或其中的真实手机号/邮箱写进仓库**，测试样本必须合成

## 方案取舍

**A. 纯规则解析（选定）**
正则 + 关键词匹配字段。零外部服务、离线、每行代码可讲清。缺点：排版怪的简历会漏字段——但用"找不到返回 null + 标注缺失字段"优雅降级，不伪装成功。

**B. 大模型提取（否决）**
泛化强但要 API key、联网，且用户无法向面试官讲清模型内部。与"讲得清"目标冲突。

**C. 规则 + AI 兜底（否决）**
最强但最复杂，初学者不宜。留作未来扩展方向写进 README。

## 设计

### 数据流
PDF 文件 → pdfplumber 逐页提取文本 → 合并为纯文本 → 各字段提取器（正则/关键词）→ 汇总成 ResumeInfo → JSON 输出

### 模块

- `app/extractor.py`：核心，纯函数。
  - `extract_text(pdf_path)` → 用 pdfplumber 打开，逐页 `extract_text()`，拼全文。
  - `extract_info(text)` → `ResumeInfo`，内部按字段调用各提取器：
    - 姓名：首个非空行，清洗多余空白；排除"简历""个人简历"等标题词。
    - 电话：`1[3-9]\d{9}`，去掉空格/横杠后匹配。
    - 邮箱：`[\w.+-]+@[\w-]+\.[\w.-]+`。
    - 性别：`性别[:：]\s*([男女])`。
    - 年龄：`年龄[:：]\s*(\d{1,3})`。
    - 现居地：`现居地[:：]\s*(\S+)`；学校：`毕业学校[:：]\s*(\S+)`。
    - 工作年限：`工作年限[:：]\s*(\S+)`。
    - 技能：预置技术关键词表（从两份真实简历里归纳：Python/FastAPI/SQLAlchemy/Redis/Celery/RAG/LangGraph/Docker/Git 等约 40 个），在"专业技能/个人技能"章节文本里做大小写不敏感匹配，去重保序输出列表。
  - `ResumeInfo` 用 Pydantic 模型，`to_json()` 导出，`missing_fields()` 报告未提取到的字段。
- `app/config.py`：技能关键词表、章节标题常量。
- `cli.py`：`python cli.py extract <pdf> [--json <out>] [--pretty]`，打印结果、可选存文件；文件不存在/非 PDF/无文本时友好报错。
- `web/app.py`：FastAPI 上传表单 → 调 extractor → 页面展示 JSON 结果 + 原始文本预览；无异步任务（解析很快，同步即可）。
- `tests/`：合成 PDF 样本（用 reportlab 生成，不存真实简历），TDD 覆盖各字段、缺失字段、技能去重、CLI、Web 上传。

### 依赖
- requirements.txt：pdfplumber, pydantic, fastapi, uvicorn, python-multipart, pytest, httpx, reportlab（仅测试生成样本）
- 锁版本策略：pdfplumber 用验证过的当前稳定版，避免再踩 OpenCV 5.x 那种版本坑

### README（面试官视角）
项目是什么、1 分钟启动、CLI/Web 用法、输出示例、字段说明、设计取舍（为何规则而非 AI）、隐私说明、测试、目录结构、CI 徽章。

## 待办（交给实现计划）

- 确认 reportlab 能生成含中文的 PDF 用作测试样本；若中文渲染麻烦，改用"合成文本直接喂 extract_info"来测字段逻辑，另用一个最小 PDF 测 extract_text 通路
- 技能关键词表在实现时定稿
- GitHub 仓库名 `resume-extractor`
