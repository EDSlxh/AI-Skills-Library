#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
Convert Markdown or HTML files to PDF using Microsoft Edge headless mode.

Usage:
    # Convert a single file
    python convert_to_pdf.py --input file.md --output file.pdf

    # Convert multiple files (batch mode)
    python convert_to_pdf.py --base-dir "H:/4年级" --files file1.md file2.md

    # Convert HTML file directly (skip MD->HTML step)
    python convert_to_pdf.py --input file.html --output file.pdf --is-html

Requirements:
    - Microsoft Edge (optional). Path resolved via env EDGE_BIN, common install paths,
      or PATH; if missing, the script prints alternatives (browser print / weasyprint).
    - For MD files: this script handles MD->HTML conversion internally (no external deps)
"""

import argparse
import os
import re
import subprocess
import sys
import tempfile
import shutil

def _resolve_edge():
    """Resolve the Edge headless binary path in a configurable, cross-platform way.

    Priority:
      1. Environment variable EDGE_BIN (explicit override)
      2. Common installation paths on Windows
      3. `msedge` / `edge` on PATH (Linux/macOS with Edge installed)
    Returns the binary path, or None if not found (caller should warn).
    """
    env = os.environ.get("EDGE_BIN")
    if env and os.path.exists(env):
        return env
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    found = shutil.which("msedge") or shutil.which("edge")
    return found or None

CSS = """
@page { size: A4; margin: 1.6cm 1.8cm; }
body {
  font-family: 'Microsoft YaHei','SimSun',sans-serif;
  font-size: 13px; line-height: 1.7;
  color: #222; background: #fff;
  max-width: 100%;
}
h1 { font-size: 20px; text-align: center; border-bottom: 2px solid #333; padding-bottom: 6px; margin-top: 18px; }
h2 { font-size: 16px; background: #e8e0d0; border-left: 4px solid #8b4513; padding: 6px 10px; page-break-after: avoid; margin-top: 20px; }
h3 { font-size: 14px; border-left: 3px solid #c9a96e; padding-left: 8px; color: #5a3e1b; page-break-after: avoid; margin-top: 14px; }
h4 { font-size: 13px; color: #333; page-break-after: avoid; margin-top: 10px; }
p { margin: 6px 0; }
table { width: 100%; border-collapse: collapse; font-size: 12.5px; page-break-inside: avoid; margin: 8px 0; }
th,td { border: 1px solid #999; padding: 5px 8px; text-align: left; }
th { background: #d9cdb3; font-weight: bold; color: #3a2a0f; }
tr:nth-child(even) td { background: #faf7f0; }
ul, ol { margin: 6px 0; padding-left: 22px; }
li { margin: 3px 0; }
code { background: #f4f0e8; padding: 1px 4px; border-radius: 3px; font-size: 12px; }
pre { background: #f4f0e8; padding: 10px; border-radius: 6px; overflow-x: auto; page-break-inside: avoid; font-size: 12px; }
blockquote { border-left: 4px solid #c9a96e; margin: 8px 0; padding: 6px 14px; background: #fdf8ef; color: #5a3e1b; }
hr { border: none; border-top: 1px dashed #ccc; margin: 16px 0; }
strong { color: #c0392b; }
"""


def md_to_html(md_text):
    """Simple markdown to HTML converter."""
    lines = md_text.split('\n')
    html_lines = []
    in_table = False
    in_code = False
    in_list = False
    list_type = None

    i = 0
    while i < len(lines):
        line = lines[i]

        if line.strip().startswith('```'):
            if in_code:
                html_lines.append('</pre>')
                in_code = False
            else:
                html_lines.append('<pre>')
                in_code = True
            i += 1
            continue
        if in_code:
            html_lines.append(line.replace('<', '&lt;').replace('>', '&gt;'))
            i += 1
            continue

        if '|' in line and line.strip().startswith('|'):
            cells = [c.strip() for c in line.strip().split('|')[1:-1]]
            if i + 1 < len(lines) and re.match(r'^\s*\|[\s\-:|]+\|?\s*$', lines[i + 1]):
                if not in_table:
                    html_lines.append('<table>')
                    in_table = True
                html_lines.append('<tr>' + ''.join(f'<th>{c}</th>' for c in cells) + '</tr>')
                i += 2
                continue
            elif in_table:
                if cells:
                    html_lines.append('<tr>' + ''.join(f'<td>{c}</td>' for c in cells) + '</tr>')
                i += 1
                continue

        if in_table and '|' not in line:
            html_lines.append('</table>')
            in_table = False

        if line.startswith('# '):
            if in_list:
                html_lines.append(f'</{list_type}>')
                in_list = False
            html_lines.append(f'<h1>{line[2:].strip()}</h1>')
        elif line.startswith('## '):
            if in_list:
                html_lines.append(f'</{list_type}>')
                in_list = False
            html_lines.append(f'<h2>{line[3:].strip()}</h2>')
        elif line.startswith('### '):
            if in_list:
                html_lines.append(f'</{list_type}>')
                in_list = False
            html_lines.append(f'<h3>{line[4:].strip()}</h3>')
        elif line.startswith('#### '):
            if in_list:
                html_lines.append(f'</{list_type}>')
                in_list = False
            html_lines.append(f'<h4>{line[5:].strip()}</h4>')
        elif line.strip() == '---' or line.strip() == '***':
            if in_list:
                html_lines.append(f'</{list_type}>')
                in_list = False
            html_lines.append('<hr>')
        elif line.strip() == '':
            if in_list:
                html_lines.append(f'</{list_type}>')
                in_list = False
            html_lines.append('')
        elif line.strip().startswith('> '):
            if in_list:
                html_lines.append(f'</{list_type}>')
                in_list = False
            content = format_inline(line.strip()[2:])
            html_lines.append(f'<blockquote>{content}</blockquote>')
        elif re.match(r'^[\-\*] ', line.strip()):
            if not in_list or list_type != 'ul':
                if in_list:
                    html_lines.append(f'</{list_type}>')
                html_lines.append('<ul>')
                in_list = True
                list_type = 'ul'
            content = format_inline(line.strip()[2:])
            html_lines.append(f'<li>{content}</li>')
        elif re.match(r'^\d+\. ', line.strip()):
            if not in_list or list_type != 'ol':
                if in_list:
                    html_lines.append(f'</{list_type}>')
                html_lines.append('<ol>')
                in_list = True
                list_type = 'ol'
            content = re.sub(r'^\d+\. ', '', line.strip())
            content = format_inline(content)
            html_lines.append(f'<li>{content}</li>')
        else:
            if in_list:
                html_lines.append(f'</{list_type}>')
                in_list = False
            content = format_inline(line.strip())
            if content:
                html_lines.append(f'<p>{content}</p>')

        i += 1

    if in_table:
        html_lines.append('</table>')
    if in_list:
        html_lines.append(f'</{list_type}>')

    return '\n'.join(html_lines)


def format_inline(text):
    """Format inline markdown: bold, code, checkboxes."""
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'`(.+?)`', r'<code>\1</code>', text)
    text = text.replace('[ ]', '&#9744;')
    text = text.replace('[x]', '&#9745;')
    text = text.replace('[X]', '&#9745;')
    return text


def convert_file(input_path, output_path, is_html=False):
    """Convert a single file to PDF.

    Auto-detects HTML files by extension (.html/.htm) even if is_html is False,
    to prevent accidental Markdown parsing of HTML content.
    """
    # Auto-detect HTML by extension — prevents catastrophic HTML-as-MD parsing
    if not is_html and input_path.lower().endswith(('.html', '.htm')):
        is_html = True
        print(f"  (auto-detected HTML file)")

    print(f"Converting: {input_path}")

    if is_html:
        with open(input_path, 'r', encoding='utf-8') as f:
            html = f.read()
        temp_html = input_path  # Use directly
    else:
        with open(input_path, 'r', encoding='utf-8') as f:
            md_text = f.read()
        md_text = re.sub(r'^---\n.*?\n---\n', '', md_text, flags=re.DOTALL)
        html_body = md_to_html(md_text)
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<style>
{CSS}
</style>
</head>
<body>
{html_body}
</body>
</html>"""
        temp_html = input_path.replace('.md', '_print.html')
        with open(temp_html, 'w', encoding='utf-8') as f:
            f.write(html)

    # 绝对路径化，避免相对 file:/// URL 导致 Edge 找不到文件
    temp_html = os.path.abspath(temp_html)
    output_path = os.path.abspath(output_path)
    prof = tempfile.mkdtemp(prefix='edge_', dir=os.path.dirname(temp_html))
    file_url = 'file:///' + temp_html.replace('\\', '/').replace(' ', '%20')
    EDGE = _resolve_edge()
    if not EDGE:
        print("  ERROR: Microsoft Edge not found. Set env EDGE_BIN to its path, or use an "
              "alternative: open the HTML in a browser and 'Print -> Save as PDF', or install "
              "weasyprint (`pip install weasyprint`) for HTML->PDF.")
        return False
    cmd = [
        EDGE,
        '--headless',
        '--disable-gpu',
        f'--user-data-dir={prof}',
        '--no-first-run',
        '--no-default-browser-check',
        f'--print-to-pdf={output_path}',
        '--no-pdf-header-footer',
        file_url
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, timeout=60)
    finally:
        shutil.rmtree(prof, ignore_errors=True)

    if os.path.exists(output_path):
        size = os.path.getsize(output_path)
        if size > 10000:
            print(f"  OK: {output_path} ({size} bytes)")
            if not is_html:
                os.remove(temp_html)
            return True
        else:
            print(f"  WARNING: PDF too small ({size} bytes)")
            return False
    else:
        print(f"  ERROR: PDF not created")
        print(f"  stderr: {result.stderr.decode('utf-8', errors='replace')[:500]}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Convert MD/HTML to PDF via Edge headless")
    parser.add_argument("--input", help="Input file path (MD or HTML)")
    parser.add_argument("--output", help="Output PDF path")
    parser.add_argument("--is-html", action="store_true", help="Input is already HTML")
    parser.add_argument("--base-dir", help="Base directory for batch mode")
    parser.add_argument("--files", nargs='+', help="List of MD files to convert (batch mode)")
    args = parser.parse_args()

    if args.input:
        if not args.output:
            args.output = args.input.rsplit('.', 1)[0] + '.pdf'
        convert_file(args.input, args.output, args.is_html)
    elif args.files:
        base = args.base_dir or '.'
        success = 0
        for md_name in args.files:
            md_path = os.path.join(base, md_name)
            pdf_path = os.path.join(base, md_name.rsplit('.', 1)[0] + '.pdf')
            if os.path.exists(md_path):
                if convert_file(md_path, pdf_path):
                    success += 1
            else:
                print(f"SKIP: {md_path} not found")
        print(f"\nDone: {success}/{len(args.files)} files converted")
    else:
        parser.error("Provide --input or --files")


if __name__ == "__main__":
    main()
