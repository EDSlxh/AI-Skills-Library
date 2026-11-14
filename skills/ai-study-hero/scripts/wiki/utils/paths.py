"""
paths.py - DATA_ROOT 路径解析工具

优先级：
  1. 命令行参数 --data-root
  2. 环境变量 KM_DATA_ROOT
  3. 当前工作目录 (cwd)

用法：
  from utils.paths import get_data_root, Paths

  root = get_data_root()          # 自动解析
  root = get_data_root("/custom") # 显式指定

  p = Paths(root)
  p.meta_concepts / "my_concept.yaml"
"""

from pathlib import Path
import os
import sys
import warnings


def get_data_root(explicit: str | None = None) -> Path:
    """
    按优先级解析 DATA_ROOT，返回 Path 对象。
    不会创建目录，只做解析。
    """
    if explicit:
        return Path(explicit).expanduser().resolve()

    env = os.environ.get("KM_DATA_ROOT")
    if env:
        return Path(env).expanduser().resolve()

    return Path.cwd()


def require_data_root(explicit: str | None = None) -> Path:
    """
    解析并验证 DATA_ROOT 存在，否则打印提示并退出。
    """
    root = get_data_root(explicit)
    if not root.exists():
        print(f"[ERROR] DATA_ROOT 不存在: {root}", file=sys.stderr)
        print("请用 --data-root 指定路径，或设置环境变量 KM_DATA_ROOT", file=sys.stderr)
        sys.exit(1)
    return root


class Paths:
    """
    以 DATA_ROOT 为基础，提供所有标准子路径。
    属性均为 Path 对象，可直接用 / 拼接子路径。
    """

    def __init__(self, root: Path | str):
        self.root = Path(root).resolve()

    # ── 原始材料 ──────────────────────────────────────────────
    @property
    def raw(self) -> Path:
        return self.root / "raw"

    @property
    def artifacts(self) -> Path:
        return self.root / "artifacts"

    @property
    def artifacts_raw(self) -> Path:
        """Deprecated: use .raw instead."""
        warnings.warn(
            "Paths.artifacts_raw is deprecated, use Paths.raw instead",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.raw

    @property
    def artifacts_cleaned(self) -> Path:
        return self.root / "artifacts" / "cleaned"

    # ── 笔记（草稿） ──────────────────────────────────────────
    @property
    def notes(self) -> Path:
        return self.root / "notes"

    # ── 已确认的理解单元 ───────────────────────────────────────
    @property
    def concepts(self) -> Path:
        return self.root / "concepts"

    # ── 元认知层 ───────────────────────────────────────────────
    @property
    def meta(self) -> Path:
        return self.root / "meta"

    @property
    def meta_concepts(self) -> Path:
        return self.root / "meta" / "concepts"

    @property
    def knowledge_gaps(self) -> Path:
        return self.root / "meta" / "knowledge_gaps.yaml"

    @property
    def understanding_map(self) -> Path:
        return self.root / "meta" / "understanding_map.yaml"

    # ── 报告 ───────────────────────────────────────────────────
    @property
    def reports(self) -> Path:
        return self.root / "reports"

    # ── 视图（PARA 分类） ─────────────────────────────────────
    @property
    def views(self) -> Path:
        return self.root / "views"

    @property
    def views_projects(self) -> Path:
        return self.root / "views" / "projects"

    @property
    def views_areas(self) -> Path:
        return self.root / "views" / "areas"

    @property
    def views_resources(self) -> Path:
        return self.root / "views" / "resources"

    @property
    def views_archive(self) -> Path:
        return self.root / "views" / "archive"

    # ── 系统脚本 ───────────────────────────────────────────────
    @property
    def system_scripts(self) -> Path:
        return self.root / "system" / "scripts"

    def ensure_dirs(self) -> None:
        """创建所有标准目录（首次初始化使用）。"""
        dirs = [
            self.raw,
            self.artifacts_cleaned,
            self.notes,
            self.concepts,
            self.meta_concepts,
            self.reports,
            self.views_projects,
            self.views_areas,
            self.views_resources,
            self.views_archive,
            self.system_scripts,
        ]
        for d in dirs:
            d.mkdir(parents=True, exist_ok=True)
        print(f"[OK] 目录结构已初始化：{self.root}")
