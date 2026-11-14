#!/usr/bin/env python3
"""
git_snapshot.py - 可选 Git 快照

在 DATA_ROOT 下创建本地 git 仓库（如果还没有），并提交一次当前快照。
用于把 meta/concepts/、knowledge_gaps.yaml、notes/ 的演化纳入版本控制，
方便回看"何时升阶""何时发现 gap"。

⚠️ 完全本地化：不 push，不配置 remote。

用法：
  python git_snapshot.py [--data-root PATH] [--message "msg"]

要求：本机已安装 git 并在 PATH 中。若没安装，本脚本会优雅退出。
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import datetime
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SCRIPTS_ROOT = _HERE.parent
sys.path.insert(0, str(_SCRIPTS_ROOT))

from utils.paths import require_data_root  # noqa: E402


GITIGNORE_DEFAULTS = """\
# knowledge-maturity defaults
__pycache__/
*.pyc
.DS_Store
"""


def have_git() -> bool:
    try:
        subprocess.run(
            ["git", "--version"], check=True,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        return True
    except (FileNotFoundError, subprocess.CalledProcessError):
        return False


def run(cmd: list[str], cwd: Path) -> tuple[int, str]:
    proc = subprocess.run(
        cmd, cwd=cwd, capture_output=True,
        encoding="utf-8", errors="replace"
    )
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def ensure_repo(root: Path) -> bool:
    if (root / ".git").exists():
        return False
    code, _ = run(["git", "init", "-q"], root)
    if code != 0:
        print(f"[ERROR] git init 失败", file=sys.stderr)
        sys.exit(1)
    gi = root / ".gitignore"
    if not gi.exists():
        gi.write_text(GITIGNORE_DEFAULTS, encoding="utf-8")
    return True


def snapshot(root: Path, message: str | None) -> None:
    initialized = ensure_repo(root)
    if initialized:
        print(f"[OK] 已初始化本地 git 仓库: {root}")

    run(["git", "add", "-A"], root)

    # 没有改动则跳过提交
    code, out = run(["git", "status", "--porcelain"], root)
    if not out:
        print("[INFO] 没有改动，跳过提交。")
        return

    msg = message or f"snapshot {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    code, out = run(["git", "commit", "-m", msg, "-q"], root)
    if code != 0:
        print(f"[ERROR] commit 失败:\n{out}", file=sys.stderr)
        sys.exit(1)
    print(f"[OK] 已提交快照: {msg}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="为 DATA_ROOT 创建本地 git 快照",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--data-root", default=None, metavar="PATH")
    parser.add_argument("--message", "-m", default=None, help="commit 消息")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not have_git():
        print("[SKIP] 系统未安装 git，跳过快照（本功能可选）。")
        sys.exit(0)
    root = require_data_root(args.data_root)
    snapshot(root, args.message)


if __name__ == "__main__":
    main()
