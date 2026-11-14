#!/usr/bin/env python3
"""
format_extractors.py - 二进制与结构化格式文本提取器（可选依赖）

每个提取器接受 Path，返回 str（提取的原始文本）或 None（失败/依赖缺失）。
所有第三方依赖均为可选——未安装时打印安装提示并返回 None，不崩溃。

返回的文本会由 extract_text.py 的 normalize_text() 进一步清洗。

支持格式：
  .pdf   → pdfplumber          (pip install pdfplumber)
  .docx  → python-docx         (pip install python-docx)
  .pptx  → python-pptx         (pip install python-pptx)
  .xlsx  → openpyxl            (pip install openpyxl)
  .ipynb → stdlib json         (无额外依赖)

不支持的格式（需更重量级依赖）：
  .doc / .ppt / .xls  — 旧版 OLE 二进制格式，需 antiword / COM / xlrd
  扫描型 PDF          — 图片 PDF 需 OCR（pytesseract），作为独立可选模块
"""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as _ET
import zipfile as _zipfile
from html.parser import HTMLParser
from pathlib import Path


# ── 内部 HTML 标签剥离（供 EPUB 使用；独立于 extract_text.py 避免循环导入）──

class _TagStripper(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._parts: list[str] = []
        self._skip: int = 0

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag.lower() in ("script", "style"):
            self._skip += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in ("script", "style") and self._skip > 0:
            self._skip -= 1

    def handle_data(self, data: str) -> None:
        if self._skip == 0:
            s = data.strip()
            if s:
                self._parts.append(s)

    def get_text(self) -> str:
        return "\n".join(self._parts)


def _html_to_text(html: str) -> str:
    stripper = _TagStripper()
    try:
        stripper.feed(html)
    except Exception:
        return html
    return stripper.get_text()


# ── PDF ──────────────────────────────────────────────────────

def extract_pdf(path: Path) -> str | None:
    """从 PDF 中提取文字层文本；扫描型 PDF 返回空字符串。"""
    try:
        import pdfplumber
    except ImportError:
        print(
            f"[SKIP] .pdf 提取需要 pdfplumber：pip install pdfplumber",
            file=sys.stderr,
        )
        return None
    try:
        with pdfplumber.open(path) as pdf:
            pages: list[str] = []
            for i, page in enumerate(pdf.pages, 1):
                text = page.extract_text()
                if text and text.strip():
                    pages.append(f"<!-- page {i} -->\n{text.strip()}")
            return "\n\n".join(pages)
    except Exception as e:
        print(f"[ERROR] PDF 提取失败 {path.name}: {e}", file=sys.stderr)
        return None


# ── Word .docx ───────────────────────────────────────────────

def extract_docx(path: Path) -> str | None:
    """提取 Word .docx 的段落文字和表格内容。"""
    try:
        import docx
    except ImportError:
        print(
            f"[SKIP] .docx 提取需要 python-docx：pip install python-docx",
            file=sys.stderr,
        )
        return None
    try:
        doc = docx.Document(str(path))
        parts: list[str] = []

        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                continue
            style_name = para.style.name if para.style else ""
            if style_name.startswith("Heading"):
                try:
                    level = int(style_name.replace("Heading", "").strip())
                except ValueError:
                    level = 1
                parts.append("#" * min(level, 6) + " " + text)
            else:
                parts.append(text)

        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells]
                line = " | ".join(cells)
                if line.replace("|", "").strip():
                    parts.append(line)

        return "\n\n".join(parts)
    except Exception as e:
        print(f"[ERROR] .docx 提取失败 {path.name}: {e}", file=sys.stderr)
        return None


# ── PowerPoint .pptx ─────────────────────────────────────────

def extract_pptx(path: Path) -> str | None:
    """提取 .pptx 每张幻灯片的文字，按幻灯片编号分节。"""
    try:
        from pptx import Presentation
    except ImportError:
        print(
            f"[SKIP] .pptx 提取需要 python-pptx：pip install python-pptx",
            file=sys.stderr,
        )
        return None
    try:
        prs = Presentation(str(path))
        slides: list[str] = []

        for i, slide in enumerate(prs.slides, 1):
            texts: list[str] = []
            for shape in slide.shapes:
                if not shape.has_text_frame:
                    continue
                for para in shape.text_frame.paragraphs:
                    text = para.text.strip()
                    if text:
                        texts.append(text)
            if texts:
                slides.append(f"## Slide {i}\n\n" + "\n\n".join(texts))

        return "\n\n".join(slides)
    except Exception as e:
        print(f"[ERROR] .pptx 提取失败 {path.name}: {e}", file=sys.stderr)
        return None


# ── Excel .xlsx ──────────────────────────────────────────────

def extract_xlsx(path: Path) -> str | None:
    """提取 .xlsx 所有 Sheet 的单元格内容，输出为管道分隔行。"""
    try:
        import openpyxl
    except ImportError:
        print(
            f"[SKIP] .xlsx 提取需要 openpyxl：pip install openpyxl",
            file=sys.stderr,
        )
        return None
    try:
        wb = openpyxl.load_workbook(str(path), read_only=True, data_only=True)
        sheets: list[str] = []

        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            rows: list[str] = []
            for row in ws.iter_rows(values_only=True):
                cells = [str(c) if c is not None else "" for c in row]
                line = " | ".join(cells)
                if line.replace("|", "").strip():
                    rows.append(line)
            if rows:
                sheets.append(f"# Sheet: {sheet_name}\n\n" + "\n".join(rows))

        wb.close()
        return "\n\n".join(sheets)
    except Exception as e:
        print(f"[ERROR] .xlsx 提取失败 {path.name}: {e}", file=sys.stderr)
        return None


# ── Jupyter Notebook .ipynb ──────────────────────────────────

def extract_ipynb(path: Path) -> str | None:
    """
    提取 Jupyter Notebook 的 markdown cell 和 code cell。
    无额外依赖，使用 stdlib json 解析。
    支持 nbformat 4（当前主流），其他版本尽力处理。
    """
    try:
        raw = path.read_text(encoding="utf-8")
        nb = json.loads(raw)
    except Exception as e:
        print(f"[ERROR] .ipynb 读取失败 {path.name}: {e}", file=sys.stderr)
        return None

    lang = (
        (nb.get("metadata") or {})
        .get("kernelspec", {})
        .get("language", "python")
    )
    cells = nb.get("cells") or []
    parts: list[str] = []

    for cell in cells:
        cell_type = cell.get("cell_type", "")
        source_lines = cell.get("source") or []
        source = "".join(source_lines)
        if not source.strip():
            continue

        if cell_type == "markdown":
            parts.append(source)

        elif cell_type == "code":
            parts.append(f"```{lang}\n{source}\n```")
            for output in cell.get("outputs") or []:
                otype = output.get("output_type", "")
                if otype in ("stream", "display_data", "execute_result"):
                    text_lines = (
                        output.get("text")
                        or output.get("data", {}).get("text/plain")
                        or []
                    )
                    out_text = "".join(text_lines).strip()
                    if out_text:
                        parts.append(f"> 输出:\n>\n> {out_text}")

        # raw cell：原样保留
        elif cell_type == "raw":
            parts.append(source)

    return "\n\n".join(parts)


# ── EPUB ─────────────────────────────────────────────────────

def extract_epub(path: Path) -> str | None:
    """
    提取 EPUB 电子书文字内容（无额外依赖，使用 stdlib zipfile + html.parser）。

    处理流程：
      1. 读取 META-INF/container.xml → 找到 OPF 包文件路径
      2. 读取 OPF → 按 spine 顺序确定内容 XHTML 文件列表
      3. 对每个 XHTML 文件调用 _html_to_text() 剥离标签
      Fallback：若 OPF 解析失败，直接扫描 ZIP 内所有 .xhtml/.html 文件
    """
    _CONTAINER_NS = "urn:oasis:names:tc:opendocument:xmlns:container"
    _OPF_NS = "http://www.idpf.org/2007/opf"

    try:
        with _zipfile.ZipFile(str(path), "r") as zf:
            # 1. 定位 OPF
            opf_path: str | None = None
            try:
                container_xml = zf.read("META-INF/container.xml").decode("utf-8", errors="replace")
                root = _ET.fromstring(container_xml)
                rf = root.find(f"{{{_CONTAINER_NS}}}rootfiles/{{{_CONTAINER_NS}}}rootfile")
                if rf is not None:
                    opf_path = rf.get("full-path")
            except Exception:
                pass

            # 2. 按 spine 顺序收集内容文件
            content_paths: list[str] = []
            if opf_path:
                try:
                    opf_dir = opf_path.rsplit("/", 1)[0] if "/" in opf_path else ""
                    opf_xml = zf.read(opf_path).decode("utf-8", errors="replace")
                    opf_root = _ET.fromstring(opf_xml)
                    # manifest id → full path
                    manifest: dict[str, str] = {}
                    for item in opf_root.findall(
                        f"{{{_OPF_NS}}}manifest/{{{_OPF_NS}}}item"
                    ):
                        mtype = item.get("media-type", "")
                        if "xhtml" in mtype or "html" in mtype:
                            href = item.get("href", "")
                            full = f"{opf_dir}/{href}" if opf_dir else href
                            manifest[item.get("id", "")] = full
                    for iref in opf_root.findall(
                        f"{{{_OPF_NS}}}spine/{{{_OPF_NS}}}itemref"
                    ):
                        idref = iref.get("idref", "")
                        if idref in manifest:
                            content_paths.append(manifest[idref])
                except Exception:
                    pass

            # Fallback：扫描所有 HTML 文件
            if not content_paths:
                content_paths = sorted(
                    n for n in zf.namelist()
                    if n.lower().endswith((".xhtml", ".html", ".htm"))
                    and "toc" not in n.lower()
                )

            # 3. 提取文本
            chapters: list[str] = []
            for cp in content_paths:
                try:
                    html_bytes = zf.read(cp)
                    html_text = html_bytes.decode("utf-8", errors="replace")
                    text = _html_to_text(html_text)
                    if text.strip():
                        chapters.append(text.strip())
                except Exception:
                    continue

            return "\n\n".join(chapters)

    except _zipfile.BadZipFile:
        print(f"[ERROR] 无效的 EPUB 文件（非 ZIP）: {path.name}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"[ERROR] EPUB 提取失败 {path.name}: {e}", file=sys.stderr)
        return None


# ── ODT (LibreOffice Writer) ─────────────────────────────────

def extract_odt(path: Path) -> str | None:
    """
    提取 ODT 文档文字内容（无额外依赖，使用 stdlib zipfile + xml.etree）。

    ODT 是 ZIP 文件，核心内容在 content.xml 中：
      - text:p  → 普通段落
      - text:h  → 标题（按 text:outline-level 转为 markdown # 标题）
    """
    _TEXT_NS = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"

    try:
        with _zipfile.ZipFile(str(path), "r") as zf:
            names = zf.namelist()
            if "content.xml" not in names:
                print(f"[WARN] ODT 缺少 content.xml: {path.name}", file=sys.stderr)
                return None
            content_xml = zf.read("content.xml").decode("utf-8", errors="replace")

        tree = _ET.fromstring(content_xml)
        parts: list[str] = []

        for elem in tree.iter():
            tag = elem.tag
            if not tag.startswith("{"):
                continue
            ns, local = tag[1:].split("}", 1)
            if ns != _TEXT_NS:
                continue
            if local not in ("p", "h"):
                continue
            text = "".join(elem.itertext()).strip()
            if not text:
                continue
            if local == "h":
                raw_level = elem.get(f"{{{_TEXT_NS}}}outline-level", "1")
                try:
                    level = max(1, min(int(raw_level), 6))
                except ValueError:
                    level = 1
                parts.append("#" * level + " " + text)
            else:
                parts.append(text)

        return "\n\n".join(parts)

    except _zipfile.BadZipFile:
        print(f"[ERROR] 无效的 ODT 文件（非 ZIP）: {path.name}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"[ERROR] ODT 提取失败 {path.name}: {e}", file=sys.stderr)
        return None


# ── 扩展名 → 提取器映射（供 extract_text.py 使用）─────────────

BINARY_EXTRACTORS: dict[str, object] = {
    ".pdf":   extract_pdf,
    ".docx":  extract_docx,
    ".pptx":  extract_pptx,
    ".xlsx":  extract_xlsx,
    ".ipynb": extract_ipynb,
    ".epub":  extract_epub,
    ".odt":   extract_odt,
}
