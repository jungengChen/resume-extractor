"""CLI 测试：通过 subprocess 调用真实命令行入口。"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_cli(*args):
    return subprocess.run(
        [sys.executable, str(ROOT / "cli.py"), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=str(ROOT),
    )


def test_cli_extract_prints_name_and_phone(synthetic_resume_pdf):
    result = run_cli("extract", synthetic_resume_pdf)

    assert result.returncode == 0
    assert "测试用户" in result.stdout
    assert "13800138000" in result.stdout


def test_cli_extract_writes_json_file(synthetic_resume_pdf, tmp_path):
    out = tmp_path / "info.json"

    result = run_cli("extract", synthetic_resume_pdf, "--json", str(out))

    assert result.returncode == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["name"] == "测试用户"
    assert "Python" in data["skills"]


def test_cli_missing_file_exits_with_chinese_error(tmp_path):
    result = run_cli("extract", str(tmp_path / "not_exist.pdf"))

    assert result.returncode != 0
    assert "找不到文件" in result.stdout + result.stderr
