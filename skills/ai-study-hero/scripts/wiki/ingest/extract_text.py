#!/usr/bin/env python3
"""
extract_text.py - 单文件文本提取

从单个文件中提取纯文本，统一为 UTF-8，去除控制字符与多余空白。
支持的文件类型由扩展名识别：

  纯文本：.md .txt .rst .org .csv .log
  代码 ：.py .js .ts .go .rs .java .c .cpp .h .yaml .yml .json
  其它 ：尝试以 UTF-8 / GBK / Latin-1 顺序读取，失败则跳过

用法：
  python extract_text.py <input_file> [--output OUTPUT_PATH]

  --output  显式输出路径；省略时只打印到 stdout

示例：
  python extract_text.py raw/spec.md
  python extract_text.py raw/note.txt --output cleaned/note.md

设计原则：
  - 不做翻译、不做摘要、不做语义处理
  - 仅做"形式清洗"：编码统一 + 控制字符过滤
  - 保留原始结构（换行、标题、列表）
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

# 将 scripts/ 根目录加入 path，以便从任意工作目录导入子包
_HERE = Path(__file__).resolve().parent
_SCRIPTS_ROOT = _HERE.parent
if str(_SCRIPTS_ROOT) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_ROOT))

try:
    from ingest.format_extractors import BINARY_EXTRACTORS  # noqa: E402
except ImportError:
    BINARY_EXTRACTORS = {}


# ── 支持的纯文本扩展 ────────────────────────────────────────────
TEXT_EXTENSIONS = {
    ".md", ".markdown", ".txt", ".rst", ".org", ".csv", ".log", ".tsv",
    ".py", ".js", ".ts", ".jsx", ".tsx", ".go", ".rs", ".java",
    ".c", ".cpp", ".h", ".hpp", ".cs",
    ".yaml", ".yml", ".json", ".toml", ".ini", ".cfg",
    ".sh", ".bash", ".zsh", ".ps1",
    ".html", ".htm", ".xml", ".css", ".scss",
    ".tex", ".latex",
}

# HTML/XML 扩展：需要剥离标签后再做文本清洗
_HTML_EXTENSIONS = {".html", ".htm", ".xml"}

# 编码尝试顺序
ENCODING_CANDIDATES = ["utf-8", "utf-8-sig", "gbk", "latin-1"]


# ── HTML/XML 标签剥离 ────────────────────────────────────────────
class _TagStripper(HTMLParser):
    """提取 HTML/XML 可见文本，跳过 <script> 和 <style> 内容。"""

    def __init__(self) -> None:
        super().__init__()
        self._parts: list[str] = []
        self._skip_depth: int = 0

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag.lower() in ("script", "style"):
            self._skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in ("script", "style") and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            stripped = data.strip()
            if stripped:
                self._parts.append(stripped)

    def get_text(self) -> str:
        return "\n".join(self._parts)


def _strip_html(text: str) -> str:
    """剥离 HTML/XML 标签，返回纯文本；解析失败时返回原始内容。"""
    stripper = _TagStripper()
    try:
        stripper.feed(text)
    except Exception:
        return text
    return stripper.get_text()

# 控制字符正则（保留 \n \r \t）
_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
# 多余空行（3 个及以上换行压缩为 2 个）
_BLANK_RE = re.compile(r"\n{3,}")


def is_text_file(path: Path) -> bool:
    """根据扩展名判断是否为可处理的文件（纯文本或已注册的二进制格式）。"""
    ext = path.suffix.lower()
    return ext in TEXT_EXTENSIONS or ext in BINARY_EXTRACTORS


def read_text_robust(path: Path) -> str | None:
    """
    按候选编码顺序尝试读取文件，全部失败返回 None。
    """
    raw = path.read_bytes()
    for enc in ENCODING_CANDIDATES:
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return None


def normalize_text(text: str) -> str:
    """
    文本清洗：
      - Unicode NFC 归一化
      - 统一换行为 \n
      - 移除控制字符
      - 压缩 3+ 连续空行为 2 个
      - 去除每行尾部空白
    """
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _CTRL_RE.sub("", text)
    text = "\n".join(line.rstrip() for line in text.split("\n"))
    text = _BLANK_RE.sub("\n\n", text)
    return text.strip() + "\n"


def extract(path: Path) -> str | None:
    """
    主入口：读取并清洗一个文件，返回清洗后的文本。
    若文件类型不支持或解码失败，返回 None。
    HTML/XML 文件会先剥离标签再做文本清洗。
    """
    if not path.exists() or not path.is_file():
        print(f"[ERROR] 文件不存在或不是文件: {path}", file=sys.stderr)
        return None

    ext = path.suffix.lower()

    # 二进制格式（PDF/docx/pptx/xlsx/ipynb）走专属提取器
    if ext in BINARY_EXTRACTORS:
        raw_text = BINARY_EXTRACTORS[ext](path)
        if raw_text is None:
            return None
        return normalize_text(raw_text)

    if ext not in TEXT_EXTENSIONS:
        print(f"[SKIP] 不支持的扩展名: {path.suffix}", file=sys.stderr)
        return None

    raw_text = read_text_robust(path)
    if raw_text is None:
        print(f"[SKIP] 无法以任何已知编码读取: {path}", file=sys.stderr)
        return None

    if ext in _HTML_EXTENSIONS:
        raw_text = _strip_html(raw_text)

    return normalize_text(raw_text)


# ── CLI ──────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="单文件文本提取与清洗",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("input", help="输入文件路径")
    parser.add_argument(
        "--output",
        default=None,
        metavar="PATH",
        help="输出文件路径（省略则打印到 stdout）",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    in_path = Path(args.input).expanduser().resolve()
    cleaned = extract(in_path)
    if cleaned is None:
        sys.exit(1)

    if args.output:
        out_path = Path(args.output).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(cleaned, encoding="utf-8")
        print(f"[OK] {in_path.name} → {out_path}")
    else:
        sys.stdout.write(cleaned)


if __name__ == "__main__":
    main()
