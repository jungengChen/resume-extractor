"""简历提取 Web 界面：上传 PDF → 展示结构化信息。"""

import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse

from app.extractor import extract, extract_text

app = FastAPI(title="简历信息提取器", version="1.0.0")

INDEX_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>简历信息提取器</title>
<style>
  body { font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif; max-width: 760px;
         margin: 40px auto; padding: 0 20px; color: #222; }
  h1 { font-size: 24px; }
  .hint { color: #666; font-size: 14px; }
  form { margin: 24px 0; padding: 20px; border: 1px solid #ddd; border-radius: 8px; }
  input[type=file] { margin: 12px 0; }
  button { background: #2563eb; color: #fff; border: 0; padding: 9px 20px;
           border-radius: 6px; cursor: pointer; font-size: 14px; }
  button:disabled { background: #999; }
  pre { background: #f6f8fa; padding: 16px; border-radius: 8px; overflow-x: auto; }
  .card { border: 1px solid #ddd; border-radius: 8px; padding: 16px 20px; margin-top: 20px; }
  .row { display: flex; gap: 12px; padding: 4px 0; }
  .label { width: 90px; color: #666; flex-shrink: 0; }
  .tag { display: inline-block; background: #e8f0fe; color: #2563eb; border-radius: 4px;
         padding: 2px 8px; margin: 2px 4px 2px 0; font-size: 13px; }
  #error { color: #c00; }
</style>
</head>
<body>
<h1>简历信息提取器</h1>
<p class="hint">上传一份文本型 PDF 简历，自动提取联系方式和技能关键词。全程离线处理，文件不会被保存。</p>
<form id="form">
  <input type="file" id="file" accept="application/pdf,.pdf" required>
  <button type="submit" id="btn">提取信息</button>
</form>
<p id="error"></p>
<div id="result"></div>
<script>
const form = document.getElementById('form');
const btn = document.getElementById('btn');
const errorEl = document.getElementById('error');
const result = document.getElementById('result');

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  errorEl.textContent = '';
  result.innerHTML = '';
  const file = document.getElementById('file').files[0];
  if (!file) return;
  btn.disabled = true;
  btn.textContent = '提取中...';
  const data = new FormData();
  data.append('file', file);
  try {
    const resp = await fetch('/extract', { method: 'POST', body: data });
    const body = await resp.json();
    if (!resp.ok) throw new Error(body.detail || '提取失败');
    const labels = {name:'姓名', phone:'电话', email:'邮箱', gender:'性别', age:'年龄',
                    location:'现居地', work_years:'工作年限', school:'毕业学校'};
    let html = '<div class="card">';
    for (const [key, label] of Object.entries(labels)) {
      const v = body[key];
      html += `<div class="row"><span class="label">${label}</span><span>${v ?? '—'}</span></div>`;
    }
    html += '<div class="row"><span class="label">技能</span><span>' +
            (body.skills.length ? body.skills.map(s => `<span class="tag">${s}</span>`).join('') : '—') +
            '</span></div>';
    if (body.note) html += `<p class="hint">${body.note}</p>`;
    html += '</div>';
    if (body.text_preview) html += '<h3>原始文本预览</h3><pre>' +
            body.text_preview.replace(/</g, '&lt;') + '</pre>';
    result.innerHTML = html;
  } catch (err) {
    errorEl.textContent = err.message;
  } finally {
    btn.disabled = false;
    btn.textContent = '提取信息';
  }
});
</script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def home():
    return INDEX_HTML


@app.post("/extract")
async def extract_resume(file: UploadFile = File(...)):
    """上传 PDF，返回结构化字段 + 原始文本预览。"""
    filename = (file.filename or "").lower()
    content_type = (file.content_type or "").lower()
    if not (filename.endswith(".pdf") or content_type == "application/pdf"):
        raise HTTPException(status_code=400, detail="只支持 PDF 文件，请上传 .pdf 格式的简历。")

    data = await file.read()
    if not data.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="文件内容不是有效的 PDF。")

    # 用系统临时文件承载上传内容，处理完立即删除
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(data)
        tmp_path = Path(tmp.name)
    try:
        info = extract(str(tmp_path))
        text = extract_text(str(tmp_path))
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"PDF 解析失败：{exc}")
    finally:
        tmp_path.unlink(missing_ok=True)

    return {**info.model_dump(), "text_preview": text[:2000]}
