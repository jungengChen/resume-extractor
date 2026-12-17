# 简历信息提取器 ResumeExtractor

[![tests](https://github.com/jungengChen/resume-extractor/actions/workflows/tests.yml/badge.svg)](https://github.com/jungengChen/resume-extractor/actions/workflows/tests.yml)

上传一份中文 PDF 简历，自动把姓名、电话、邮箱、技能这些关键信息抠出来，整理成结构化数据。全程在你自己电脑上跑，不联网、不上传、不调用任何 AI 接口。

这是我做的一个小工具，练的是"文档解析 → 规则提取 → 结构化输出 → 命令行 + 网页界面 → 测试"这条完整链路。

## 它能提取什么

| 字段 | 说明 |
|------|------|
| 姓名 | 简历首行，自动跳过"个人简历"这类标题 |
| 电话 | 11 位手机号，自动去掉中间的空格 |
| 邮箱 | 标准邮箱格式 |
| 性别 / 年龄 | 从"性别：男 年龄：28"这类标签行读取 |
| 现居地 / 工作年限 / 毕业学校 | 标签行读取，兼容中英文冒号 |
| 技能 | 从"专业技能/个人技能"段落里识别约 60 种常见技术名词，去重保序 |

提取不到的字段会返回 `null`，不会瞎猜；找不到文本层的 PDF（扫描件）会明确提示。

## 技术栈

- **pdfplumber** — 读取 PDF 文本（唯一解析依赖，纯 Python、支持中文）
- **Pydantic** — 定义数据结构、导出 JSON
- **FastAPI** — 网页上传界面
- **pytest** — 自动化测试

## 快速开始

```bash
# 1. 进入项目
cd resume-extractor

# 2. 创建虚拟环境
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# 3. 安装依赖
pip install -r requirements.txt
```

## 用法一：命令行

```bash
# 终端里友好展示提取结果
python cli.py extract 简历.pdf

# 存成 JSON 文件
python cli.py extract 简历.pdf --json info.json --pretty
```

输出示例：

```
提取结果：
  姓名: 张三
  电话: 13800138000
  邮箱: zhangsan@example.com
  性别: 男
  年龄: 28
  现居地: 深圳
  工作年限: 5+
  技能: Python, FastAPI, Redis, PostgreSQL, Docker
```

## 用法二：网页界面

```bash
uvicorn web.app:app --reload
```

然后打开 http://127.0.0.1:8000 ，选一个 PDF 上传，页面会显示提取到的字段和原始文本预览。

## 跑测试

```bash
pytest -q
```

18 条测试全过。测试用的 PDF 都是代码现场合成的假简历（reportlab 生成），仓库里**没有任何真实简历数据**。

## 我为什么这么做（设计取舍）

- **用规则，不用大模型**：规则式提取离线可跑、每行代码都讲得清、不需要 API key。大模型泛化更强，但要联网、要花钱，而且解释不清内部原理，面试时反而是减分项。如果以后要升级，"规则打底 + AI 兜底"是个自然的扩展方向。
- **技能只在技能段落里找**：正文里提一句"我用过 Python"不算技能，只有"专业技能"章节里的才算，这样误报少很多。
- **只支持文本型 PDF**：扫描件需要先 OCR，那是另一个更大的话题，这里明确提示用户，不假装成功。
- **字段找不到就留空**：宁可如实说没提取到，也不瞎填一个错的值。

## 隐私说明

工具完全离线运行，上传的 PDF 只在处理时用到临时文件，处理完立刻删除，不会被保存或发出去。仓库里所有测试数据都是合成的虚构信息。

## 目录结构

```
resume-extractor/
├── app/
│   ├── extractor.py      # 核心：文本提取 + 字段规则
│   └── config.py         # 技能关键词表
├── web/app.py            # FastAPI 上传界面
├── cli.py                # 命令行入口
├── tests/                # 合成样本的自动化测试
└── .github/workflows/    # GitHub Actions：push 后自动跑测试
```
