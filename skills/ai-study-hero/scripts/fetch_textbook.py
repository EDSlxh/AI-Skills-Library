# -*- coding: utf-8 -*-
"""
fetch_textbook.py — 从「国家中小学智慧教育平台」下载官方电子课本到 raw/

参考项目（上游，MIT 协议）：tchMaterial-parser
  https://github.com/happycola233/tchMaterial-parser
本脚本为无 GUI 的 headless 实现，仅依赖 Python 标准库（urllib / json / ...），
复刻其「课本目录检索 + 详情解析 + PDF 直链下载 + 章节页码映射」的核心逻辑，
并额外产出供 wiki 引擎（Phase 2）消费的章节清单（manifest.json）。

版权边界（与本仓库 ai-study-hero 一致）：
- 下载的课本仅存于本地 raw/（已被 .gitignore 忽略，不入库、不分发）。
- 资源版权归国家中小学智慧教育平台及相关权利人所有，仅限个人学习与教学参考。
- 由 raw/ 生成的 notes / HTML / 任务卡 必须是 LLM 的「提炼摘要」，不得大段复述原文。

依赖：仅 Python 3.8+ 标准库。
用法：
  python fetch_textbook.py search "数学 四年级"
  python fetch_textbook.py fetch <contentId> --subject 数学
  python fetch_textbook.py fetch-query "数学 四年级 人教版" --subject 数学
  # 可选：--raw-root <dir> 指定 raw 根目录（默认脚本同级 ../raw）
  # 可选：--no-bookmarks 不获取章节页码
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


def _normalize_url(url):
    """对 URL 路径中的空格/中文等非安全字符做 percent-encode（requests 会自动做，urllib 不会）。"""
    p = urllib.parse.urlparse(url)
    path = urllib.parse.quote(p.path, safe="/")
    return p._replace(path=path).geturl()

# ----------------------------------------------------------------------------
# 端点常量（与 tchMaterial-parser 一致）
# ----------------------------------------------------------------------------
TAGS_URL = "https://s-file-1.ykt.cbern.com.cn/zxx/ndrs/tags/tch_material_tag.json"
VERSION_URL = "https://s-file-1.ykt.cbern.com.cn/zxx/ndrs/resources/tch_material/version/data_version.json"
DETAIL_URL = "https://s-file-1.ykt.cbern.com.cn/zxx/ndrv2/resources/tch_material/details/{content_id}.json"
MAPPING_HOST = "https://r1-ndr-private.ykt.cbern.com.cn"
TREE_URL = "https://s-file-1.ykt.cbern.com.cn/zxx/ndrv2/national_lesson/trees/{ebook_id}.json"
PREVIEW_URL = (
    "https://basic.smartedu.cn/tchMaterial/detail?"
    "contentType=assets_document&contentId={content_id}&catalogType=tchMaterial&subCatalog=tchMaterial"
)

# 默认请求头（tchMaterial-parser network.py：无 Token 时用 Bearer 0 伪头部也能拉到多数课本）
DEFAULT_HEADERS = {
    "Authorization": "Bearer 0",
    "X-ND-AUTH": 'MAC id="0",nonce="0",mac="0"',
    "User-Agent": "Mozilla/5.0 (compatible; ai-study-hero/fetch_textbook)",
}

HTTP_TIMEOUT = 20
MAX_RETRIES = 2

SOURCE_NOTICE = """教材来源：国家中小学智慧教育平台 (https://basic.smartedu.cn/tchMaterial/)
版权声明：资源版权归原平台及相关权利人所有。
使用限制：仅限个人学习与教学参考，禁止商业用途或二次分发。
本目录内容不纳入版本控制（已 gitignore），请勿上传或分享其中的课本文件。
上游下载工具参考：tchMaterial-parser (MIT) https://github.com/happycola233/tchMaterial-parser
"""


# ----------------------------------------------------------------------------
# 网络辅助
# ----------------------------------------------------------------------------
def _request(url, binary=False, timeout=HTTP_TIMEOUT):
    last_err = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            req = urllib.request.Request(_normalize_url(url), headers=DEFAULT_HEADERS)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read()
                return data if binary else json.loads(data.decode("utf-8"))
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as e:
            last_err = e
            if attempt < MAX_RETRIES:
                time.sleep(1.5 * (attempt + 1))
    raise last_err


# ----------------------------------------------------------------------------
# 目录检索（复刻 tchMaterial-parser catalog.py）
# ----------------------------------------------------------------------------
def _build_tag_display(tags):
    """把层级 tags 展开成 {tag_id: display_name} 扁平映射。

    结构：每个节点同时含 children 与 hierarchies（镜像），tag_name 在子节点上，
    顶层节点无 tag_name。递归方式严格对齐 tchMaterial-parser 的 parse_hierarchy。
    """
    out = {}

    def walk(hierarchy):
        for h in hierarchy:  # h 含 children
            for ch in h.get("children", []):
                out[ch["tag_id"]] = ch["tag_name"]
                if ch.get("hierarchies"):
                    walk(ch["hierarchies"])

    walk(tags)
    return out


def fetch_book_list():
    """返回扁平课本列表：[{id, title, path}]，path 为可读的分类路径字符串。"""
    tags_data = _request(TAGS_URL)
    tag_display = _build_tag_display(tags_data.get("hierarchies", []))

    ver = _request(VERSION_URL)
    urls = ver.get("urls", "")
    urls = urls.split(",") if isinstance(urls, str) else list(urls)

    books = []
    for url in urls:
        url = url.strip()
        if not url:
            continue
        try:
            data = _request(url)
        except Exception as e:  # 单个分片失败不影响整体
            print(f"  [warn] 分片拉取失败: {url[:80]}... ({e})", file=sys.stderr)
            continue
        for book in data:
            tag_paths = book.get("tag_paths")
            if not tag_paths:
                continue
            raw_path = tag_paths[0]
            parts = [tag_display.get(t, t) for t in raw_path.split("/")]
            title = book.get("title") or book.get("name") or f"(未知课本 {book['id']})"
            books.append({"id": book["id"], "title": title, "path": " / ".join(parts)})
    return books


def search_books(query, books):
    """按关键词（学科/年级/版本等）过滤课本列表。"""
    keywords = query.casefold().split()
    if not keywords:
        return books
    result = []
    for b in books:
        haystack = f"{b['path']} {b['title']}".casefold()
        if all(kw in haystack for kw in keywords):
            result.append(b)
    return result


# ----------------------------------------------------------------------------
# 详情解析 + 章节页码映射（复刻 tchMaterial-parser api.py）
# ----------------------------------------------------------------------------
def _resource_url(item):
    storage = item.get("ti_storage")
    if storage:
        return storage.replace("cs_path:${ref-path}", MAPPING_HOST)
    for u in item.get("ti_storages", []) or []:
        if u:
            return u
    return None


def parse_detail(content_id, with_bookmarks=True):
    """返回 (title, pdf_url, fmt, chapters)。chapters: [{title, page_index}]。"""
    data = _request(DETAIL_URL.format(content_id=content_id))
    items = data.get("ti_items", [])
    title = data.get("title", content_id)
    pdf_url = None
    fmt = "pdf"
    chapters = []

    for item in items:
        if not item.get("ti_is_source_file"):
            continue
        fmt = item.get("ti_format") or "pdf"
        if fmt == "folder":
            continue
        pdf_url = _resource_url(item)
        if pdf_url:
            break
    if not pdf_url:
        return None

    if with_bookmarks and fmt == "pdf":
        chapters = _fetch_chapters(items)
    return title, pdf_url, fmt, chapters


def _fetch_chapters(items):
    """通过 ebook_mapping + tree 接口组合出 章节 → 页码 映射。"""
    mapping_url = None
    for item in items:
        if item.get("ti_file_flag") == "ebook_mapping":
            mapping_url = _resource_url(item)
            break
    if not mapping_url:
        return []

    try:
        map_data = _request(mapping_url)
        ebook_id = map_data.get("ebook_id")
        page_map = [
            {"node_id": m["node_id"], "page_number": m.get("page_number", 1)}
            for m in (map_data.get("mappings") or [])
        ]
        if not ebook_id:
            return _fallback_chapters(page_map)

        tree_data = _request(TREE_URL.format(ebook_id=ebook_id))

        def process(nodes):
            out = []
            for node in nodes:
                page = next((m["page_number"] for m in page_map if m["node_id"] == node["id"]), None)
                item = {"title": node.get("title", ""), "page_index": page}
                children = node.get("child_nodes") or []
                if children:
                    item["children"] = process(children)
                out.append(item)
            return out

        if isinstance(tree_data, list):
            return process(tree_data)
        if isinstance(tree_data, dict) and tree_data.get("child_nodes"):
            return process(tree_data["child_nodes"])
        return _fallback_chapters(page_map)
    except Exception as e:
        print(f"  [warn] 章节映射获取失败（将退化为基础页码索引）: {e}", file=sys.stderr)
        return _fallback_chapters(page_map)


def _fallback_chapters(page_map):
    if not page_map:
        return []
    page_map = sorted(page_map, key=lambda x: x["page_number"])
    return [
        {"title": f"第 {i + 1} 节 (P{m['page_number']})", "page_index": m["page_number"]}
        for i, m in enumerate(page_map)
    ]


# ----------------------------------------------------------------------------
# 下载
# ----------------------------------------------------------------------------
def _safe_filename(name):
    return re.sub(r'[\\/:*?"<>|\r\n\t]+', "_", name).strip().strip(".")


def _write_manifest(manifest_path, title, content_id, pdf_url, fmt, chapters):
    manifest = {
        "title": title,
        "content_id": content_id,
        "source_url": PREVIEW_URL.format(content_id=content_id),
        "format": fmt,
        "downloaded_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "chapters": chapters,
        "license": "版权归国家中小学智慧教育平台及相关权利人所有；仅限个人学习与教学参考，禁止二次分发。",
    }
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _read_downloaded_at(manifest_path):
    try:
        return json.loads(manifest_path.read_text(encoding="utf-8")).get("downloaded_at", "?")
    except Exception:
        return "?"


def download_book(content_id, subject, raw_root, with_bookmarks=True, force=False):
    # 1) 解析详情（轻量 API 调用：标题 / PDF 直链 / 章节页码）
    info = parse_detail(content_id, with_bookmarks=with_bookmarks)
    if not info:
        print(f"[error] 未解析到可下载资源：content_id={content_id}", file=sys.stderr)
        return None

    title, pdf_url, fmt, chapters = info
    raw_root = Path(raw_root)
    subject_dir = raw_root / subject
    subject_dir.mkdir(parents=True, exist_ok=True)

    # 本地缓存根目录的 .gitignore（保证教材无论装在何处都不入库）
    gitignore_path = raw_root / ".gitignore"
    if not gitignore_path.exists():
        gitignore_path.write_text(
            "# ai-study-hero raw/ : 本地教材缓存，含受版权课本，禁止入库/分发\n*\n!.gitignore\n",
            encoding="utf-8",
        )

    # 版权声明（每学科目录一份，幂等）
    notice_path = subject_dir / "SOURCE_NOTICE.txt"
    if not notice_path.exists():
        notice_path.write_text(SOURCE_NOTICE, encoding="utf-8")

    safe = _safe_filename(title)
    pdf_path = subject_dir / f"{safe}.pdf"
    manifest_path = subject_dir / f"{safe}.manifest.json"

    # 2) 幂等：已缓存且非强制刷新 → 跳过下载（仅按需补全 manifest）
    if pdf_path.exists() and not force:
        print(f"已缓存，跳过下载：{pdf_path}")
        if not manifest_path.exists():
            _write_manifest(manifest_path, title, content_id, pdf_url, fmt, chapters)
            print(f"  -> 补全 manifest: {manifest_path}")
        else:
            print(f"  -> manifest 已存在（downloaded_at={_read_downloaded_at(manifest_path)}）")
        return pdf_path

    # 3) 下载（--refresh 或首次）
    print(f"下载中：{title}\n  -> {pdf_path}")
    _download_file(pdf_url, pdf_path)
    _write_manifest(manifest_path, title, content_id, pdf_url, fmt, chapters)
    print(f"  -> manifest: {manifest_path}（章节 {len(chapters)} 条）")
    return pdf_path


def _download_file(url, dest_path):
    req = urllib.request.Request(_normalize_url(url), headers=DEFAULT_HEADERS)
    with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT * 3) as resp:
        total = int(resp.headers.get("Content-Length", 0) or 0)
        written = 0
        chunk = 1024 * 256
        with open(dest_path, "wb") as f:
            while True:
                buf = resp.read(chunk)
                if not buf:
                    break
                f.write(buf)
                written += len(buf)
                if total:
                    pct = written * 100 // total
                    print(f"    {pct:3d}% ({written // 1024} KB)", end="\r", flush=True)
        print()


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------
def _default_raw_root():
    # 默认落在「用户工作目录」下的 raw/（通常是调用本脚本时的 workspace 根），
    # 而不是 skill 自身目录内。可用 --raw-root 覆盖。
    return Path.cwd() / "raw"


def cmd_search(args):
    print("正在拉取平台课本目录（首次可能较慢）...")
    books = fetch_book_list()
    matched = search_books(args.query, books)
    if not matched:
        print(f"未匹配到含关键词「{args.query}」的课本。可尝试更宽泛的关键词，如「数学」「语文 七年级」。")
        return
    print(f"\n匹配到 {len(matched)} 本（显示前 {min(args.limit, len(matched))} 本）：")
    for b in matched[: args.limit]:
        print(f"  - {b['title']}")
        print(f"      分类: {b['path']}")
        print(f"      contentId: {b['id']}")
    print(f"\n下载示例：")
    print(f"  python {Path(__file__).name} fetch {matched[0]['id']} --subject <学科>")
    print(f"  python {Path(__file__).name} fetch-query \"{args.query}\" --subject <学科>")


def cmd_fetch(args):
    raw_root = Path(args.raw_root) if args.raw_root else _default_raw_root()
    download_book(args.content_id, args.subject, raw_root, with_bookmarks=not args.no_bookmarks, force=args.refresh)


def cmd_fetch_query(args):
    print("正在检索匹配课本...")
    books = fetch_book_list()
    matched = search_books(args.query, books)
    if not matched:
        print(f"未匹配到含关键词「{args.query}」的课本。")
        return
    if len(matched) > 1:
        print(f"匹配到 {len(matched)} 本，默认取第一本：{matched[0]['title']}")
        for i, b in enumerate(matched[:10]):
            print(f"  [{i}] {b['title']}  ({b['path']})")
    chosen = matched[0]
    raw_root = Path(args.raw_root) if args.raw_root else _default_raw_root()
    download_book(chosen["id"], args.subject, raw_root, with_bookmarks=not args.no_bookmarks, force=args.refresh)


def main():
    parser = argparse.ArgumentParser(
        description="从国家中小学智慧教育平台下载官方电子课本到 raw/（参考 tchMaterial-parser，MIT）"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_search = sub.add_parser("search", help="按关键词检索平台上可用课本")
    p_search.add_argument("query", help="如「数学 四年级」「语文 七年级 人教版」")
    p_search.add_argument("--limit", type=int, default=20)
    p_search.set_defaults(func=cmd_search)

    p_fetch = sub.add_parser("fetch", help="按 contentId 下载指定课本")
    p_fetch.add_argument("content_id")
    p_fetch.add_argument("--subject", required=True, help="学科目录名，如 数学 / 语文")
    p_fetch.add_argument("--raw-root", default=None)
    p_fetch.add_argument("--no-bookmarks", action="store_true")
    p_fetch.add_argument("--refresh", action="store_true",
                         help="强制重新下载平台当前版本（忽略已缓存的 PDF）")
    p_fetch.set_defaults(func=cmd_fetch)

    p_fq = sub.add_parser("fetch-query", help="按关键词检索并下载第一本匹配课本")
    p_fq.add_argument("query")
    p_fq.add_argument("--subject", required=True)
    p_fq.add_argument("--raw-root", default=None)
    p_fq.add_argument("--no-bookmarks", action="store_true")
    p_fq.add_argument("--refresh", action="store_true",
                      help="强制重新下载平台当前版本（忽略已缓存的 PDF）")
    p_fq.set_defaults(func=cmd_fetch_query)

    args = parser.parse_args()
    try:
        args.func(args)
    except Exception as e:
        print(f"[error] {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
