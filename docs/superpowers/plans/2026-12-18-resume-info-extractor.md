# Resume Extractor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 从中文文本型 PDF 简历提取联系信息与技能关键词，做成可上 GitHub 的完整项目（CLI + Web + 测试 + README + CI）。

**Architecture:** pdfplumber 提全文 → 纯函数式规则提取器按字段正则/关键词匹配 → Pydantic 模型汇总为 JSON。Web 层同步调用（解析很快），不需要异步任务队列。

**Tech Stack:** Python 3.13, pdfplumber, pydantic v2, fastapi, uvicorn, python-multipart, pytest, httpx, reportlab（仅测试合成 PDF）

**Spec:** docs/superpowers/specs/2026-12-18-resume-info-extractor-design.md

## Global Constraints

- 唯一 PDF 解析依赖 pdfplumber；不引入 OCR、不接大模型 API
- 测试样本必须用 reportlab 合成的假简历，**绝不把用户真实简历或真实手机号/邮箱写进仓库**
- 字段提取失败返回 null，并在 missing_fields 中列出，不伪装成功
- 所有用户可见文案用中文
- 虚拟环境用 `.venv`，Windows 下解释器路径 `.venv/Scripts/python.exe`

## Review Focus

- 扫描件/图片型 PDF（无文本层）→ extract_text 返回空字符串，extract_info 给出全 null + 明确提示"可能是扫描件"，不能静默成功
- 字段值前后有全角/半角空格、冒号混用（: / ：）→ 都要匹配
- 同一字段出现多次（如页眉重复姓名）→ 取第一次出现
- 技能关键词大小写混写（Redis / redis / RESTAPI）→ 大小写不敏感，去重保序
- 非 PDF 文件 / 损坏 PDF / 文件不存在 → 友好中文错误，不抛裸栈给 CLI 用户

---

### Task 1: 骨架、依赖与合成 PDF 测试夹具

**Files:**
- Create: requirements.txt, .gitignore, app/__init__.py, tests/__init__.py, tests/conftest.py

**Interfaces:**
- Produces: `tests/conftest.py` 提供 fixture `synthetic_resume_pdf(tmp_path)` → 用 reportlab + STSong-Light 生成含固定假信息（姓名"测试用户"、电话 13800138000、邮箱 test@example.com、性别男、年龄 28、现居地深圳、工作年限 5+、技能段落含 Python/Redis）的 PDF，返回路径字符串；fixture `sample_text` → 同一份内容的纯文本字符串

- [ ] **Step 1: 建目录 + 写 requirements.txt 和 .gitignore**
- [ ] **Step 2: 建虚拟环境并安装依赖，确认 import 成功**
- [ ] **Step 3: 写 conftest.py 两个 fixture，跑一个临时断言确认 PDF 能被 pdfplumber 读回**
- [ ] **Step 4: 提交**

### Task 2: TDD 实现文本提取 extract_text

**Files:**
- Create: app/extractor.py（先只放 extract_text）, tests/test_extractor.py
- Test: tests/test_extractor.py

**Interfaces:**
- Produces: `extract_text(pdf_path: str | Path) -> str`

- [ ] **Step 1: 写失败测试** — 合成 PDF 提取文本包含"测试用户"和"13800138000"
- [ ] **Step 2: 跑测试确认失败**
- [ ] **Step 3: 实现 extract_text（pdfplumber 逐页 extract_text 拼接，None 页跳过）**
- [ ] **Step 4: 跑测试确认通过**
- [ ] **Step 5: 提交**

### Task 3: TDD 实现字段提取核心（联系信息）

**Files:**
- Modify: app/extractor.py, tests/test_extractor.py

**Interfaces:**
- Produces: `extract_info(text: str) -> ResumeInfo`，第一版字段 name/phone/email/gender/age/location/work_years

- [ ] **Step 1: 写失败测试** — 用 sample_text 断言每个字段精确值；另写测试：冒号中英文混用、值前后空格、字段缺失返回 None、重复字段取首个
- [ ] **Step 2: 跑测试确认失败**
- [ ] **Step 3: 实现 ResumeInfo（Pydantic）和 extract_info 的联系信息部分**
- [ ] **Step 4: 跑测试确认通过**
- [ ] **Step 5: 提交**

### Task 4: TDD 实现技能关键词提取与汇总输出

**Files:**
- Create: app/config.py
- Modify: app/extractor.py, tests/test_extractor.py

**Interfaces:**
- Produces: `ResumeInfo.skills: list[str]`, `ResumeInfo.missing_fields() -> list[str]`, `ResumeInfo.to_json(pretty: bool = False) -> str`

- [ ] **Step 1: 写失败测试** — 技能段落识别大小写混写的关键词、去重保序、不在技能段的技术词不误抓；missing_fields 列出空字段；to_json 输出合法 JSON
- [ ] **Step 2: 跑测试确认失败**
- [ ] **Step 3: 在 app/config.py 写技能关键词表（约 40 个，从真实简历归纳但不含个人信息）+ 章节标题常量；实现技能提取**
- [ ] **Step 4: 跑测试确认通过**
- [ ] **Step 5: 提交**

### Task 5: TDD 实现端到端 extract + 异常路径

**Files:**
- Modify: app/extractor.py, tests/test_extractor.py

**Interfaces:**
- Produces: `extract(pdf_path: str | Path) -> ResumeInfo`

- [ ] **Step 1: 写失败测试** — extract(合成PDF路径) 各字段正确；空 PDF 文本时 missing_fields 覆盖全部字段且 info 提示扫描件
- [ ] **Step 2: 跑测试确认失败**
- [ ] **Step 3: 实现 extract = extract_info(extract_text(path))，空文本走降级分支**
- [ ] **Step 4: 跑测试确认通过**
- [ ] **Step 5: 提交**

### Task 6: 实现命令行工具

**Files:**
- Create: cli.py, tests/test_cli.py

- [ ] **Step 1: 写失败测试** — CliRunner 调 extract 命令，输出包含姓名电话；`--json` 写出文件；文件不存在返回非零退出码和中文错误
- [ ] **Step 2: 跑测试确认失败**
- [ ] **Step 3: 用 argparse 实现 cli.py（子命令 extract、--json、--pretty），异常捕获为中文错误 + exit 1**
- [ ] **Step 4: 跑测试确认通过，并用真实 CLI 命令跑一次合成 PDF**
- [ ] **Step 5: 提交**

### Task 7: 实现 Web 上传界面

**Files:**
- Create: web/__init__.py, web/app.py, tests/test_web.py

- [ ] **Step 1: 写失败测试** — TestClient GET / 返回上传表单；POST /extract 上传合成 PDF 返回 JSON 含姓名字段；上传非 PDF 返回 400
- [ ] **Step 2: 跑测试确认失败**
- [ ] **Step 3: 实现 FastAPI：首页上传表单（中文）、POST /extract 接收 UploadFile → 存临时文件 → 调 extract → 返回 JSON + 纯文本预览；校验 Content-Type/扩展名**
- [ ] **Step 4: 跑测试确认通过，真实启动 uvicorn 用 curl 上传走一遍**
- [ ] **Step 5: 提交**

### Task 8: README、CI、全量验证与推送准备

**Files:**
- Create: README.md, .github/workflows/tests.yml, pytest.ini

- [ ] **Step 1: 写 pytest.ini（pythonpath = .，修 CI 的 ModuleNotFoundError）**
- [ ] **Step 2: 写 GitHub Actions（Python 3.11 + pip install -r requirements.txt + pytest）**
- [ ] **Step 3: 写面试官视角 README（亮点/快速开始/CLI+Web 用法/输出示例/字段说明/设计取舍/隐私/测试/目录）**
- [ ] **Step 4: 全量 pytest + CLI + Web 三路验证，确认全绿**
- [ ] **Step 5: git 提交（身份 JungengChen <JungengChen@users.noreply.github.com>），等待用户建空仓库后 push**
