"""
yaml_io.py - YAML 读写工具

提供带错误处理的 YAML 读写函数，统一编码（UTF-8）和格式（allow_unicode）。

用法：
  from utils.yaml_io import load_yaml, save_yaml, load_or_default

  data = load_yaml(path)
  save_yaml(path, data)
  data = load_or_default(path, default={"gaps": []})
"""

from pathlib import Path
from datetime import date, datetime
from typing import Any
import sys

try:
    import yaml
except ImportError:
    print("[ERROR] 缺少依赖：请运行 pip install pyyaml", file=sys.stderr)
    sys.exit(1)


# ── schema 版本（所有受管 yaml 文件统一带 schema_version） ────
SCHEMA_VERSION = 1


# ── 时间工具：单点真理，跨脚本统一 ─────────────────────────────

def today_iso() -> str:
    """返回今天的 ISO 字符串 (YYYY-MM-DD)。所有日期写入都应用这个。"""
    return date.today().isoformat()


def parse_date(raw: Any) -> date:
    """
    宽容地把 str / date / datetime 转换为 date。
    传入 None 或解析失败时抛 ValueError —— 调用方按需 try/except。
    """
    if raw is None:
        raise ValueError("date is None")
    if isinstance(raw, datetime):
        return raw.date()
    if isinstance(raw, date):
        return raw
    return date.fromisoformat(str(raw))


# ── schema_version 注入 ──────────────────────────────────────

def with_schema_version(data: dict, version: int = SCHEMA_VERSION) -> dict:
    """
    返回新 dict，schema_version 放在最前面。若已存在则保留原值。
    用法：save_yaml(path, with_schema_version(data))
    """
    if not isinstance(data, dict):
        return data
    if "schema_version" in data:
        return data
    return {"schema_version": version, **data}


# ── 自定义 Dumper：date 序列化为 YYYY-MM-DD 字符串 ────────────
class _DateDumper(yaml.Dumper):
    pass


def _represent_date(dumper: yaml.Dumper, d: date) -> yaml.ScalarNode:
    return dumper.represent_scalar("tag:yaml.org,2002:str", d.isoformat())


_DateDumper.add_representer(date, _represent_date)
_DateDumper.add_representer(datetime, _represent_date)


# ── 公开 API ──────────────────────────────────────────────────

def load_yaml(path: Path | str) -> dict[str, Any]:
    """
    读取 YAML 文件，返回 dict。
    文件不存在时抛出 FileNotFoundError。
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"文件不存在: {p}")
    with open(p, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data if data is not None else {}


_MISSING = object()


def load_or_default(path: Path | str, default: Any = _MISSING) -> Any:
    """
    读取 YAML 文件，不存在时返回 default。
    - 未传 default：返回空 dict {}
    - 传 default=None：返回 None（用于区分"文件不存在"和"文件为空 dict"）
    """
    if default is _MISSING:
        default = {}
    p = Path(path)
    if not p.exists():
        return default
    try:
        return load_yaml(p)
    except Exception:
        return default


def save_yaml(path: Path | str, data: Any) -> None:
    """
    将 data 写入 YAML 文件（覆盖）。
    自动创建父目录。
    """
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        yaml.dump(
            data,
            f,
            Dumper=_DateDumper,
            allow_unicode=True,
            default_flow_style=False,
            sort_keys=False,
        )


def load_frontmatter(md_path: Path | str) -> tuple[dict[str, Any], str]:
    """
    解析 Markdown 文件的 YAML frontmatter。
    返回 (frontmatter_dict, body_str)。
    frontmatter 不存在时返回 ({}, 原始内容)。
    """
    p = Path(md_path)
    content = p.read_text(encoding="utf-8")
    if not content.startswith("---"):
        return {}, content

    parts = content.split("---", 2)
    if len(parts) < 3:
        return {}, content

    fm = yaml.safe_load(parts[1]) or {}
    body = parts[2].lstrip("\n")
    return fm, body


def save_frontmatter(md_path: Path | str, fm: dict[str, Any], body: str) -> None:
    """
    将更新后的 frontmatter + body 写回 Markdown 文件。
    """
    p = Path(md_path)
    fm_str = yaml.dump(
        fm,
        Dumper=_DateDumper,
        allow_unicode=True,
        default_flow_style=False,
        sort_keys=False,
    )
    p.write_text(f"---\n{fm_str}---\n\n{body}", encoding="utf-8")
