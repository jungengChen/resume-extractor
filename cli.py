"""命令行入口：从 PDF 简历提取信息。

用法：
    python cli.py extract 简历.pdf
    python cli.py extract 简历.pdf --json info.json --pretty
"""

import argparse
import sys
from pathlib import Path

from app.extractor import extract


def _print_info(info) -> None:
    """在终端友好展示提取结果。"""
    labels = {
        "name": "姓名",
        "phone": "电话",
        "email": "邮箱",
        "gender": "性别",
        "age": "年龄",
        "location": "现居地",
        "work_years": "工作年限",
        "school": "毕业学校",
    }
    print("提取结果：")
    for field, label in labels.items():
        value = getattr(info, field)
        print(f"  {label}: {value if value is not None else '—'}")

    if info.skills:
        print(f"  技能: {', '.join(info.skills)}")
    else:
        print("  技能: —")

    missing = info.missing_fields()
    if missing:
        print(f"\n未提取到的字段: {', '.join(missing)}")
    if info.note:
        print(f"\n提示: {info.note}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="从 PDF 简历提取个人信息（离线、规则式）")
    sub = parser.add_subparsers(dest="command", required=True)

    p_extract = sub.add_parser("extract", help="提取一份 PDF 简历的信息")
    p_extract.add_argument("pdf", help="PDF 简历文件路径")
    p_extract.add_argument("--json", dest="json_out", help="将结果保存为 JSON 文件")
    p_extract.add_argument("--pretty", action="store_true", help="终端输出格式化 JSON")

    args = parser.parse_args(argv)

    if args.command == "extract":
        pdf_path = Path(args.pdf)
        if not pdf_path.exists():
            print(f"错误：找不到文件 {pdf_path}", file=sys.stderr)
            return 1
        if pdf_path.suffix.lower() != ".pdf":
            print(f"错误：{pdf_path} 不是 PDF 文件", file=sys.stderr)
            return 1

        try:
            info = extract(pdf_path)
        except Exception as exc:
            print(f"错误：无法解析 PDF——{exc}", file=sys.stderr)
            return 1

        if args.json_out:
            out = Path(args.json_out)
            out.write_text(info.to_json(pretty=True), encoding="utf-8")
            print(f"已保存 JSON 到 {out}")

        if args.pretty or not args.json_out:
            if args.pretty:
                print(info.to_json(pretty=True))
            else:
                _print_info(info)
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
