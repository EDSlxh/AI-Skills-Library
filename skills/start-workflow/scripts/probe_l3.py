"""Check approved L3 dependency files without importing or executing them."""

import argparse
import hashlib
import json
from pathlib import Path
import sys


LOCK = Path(__file__).resolve().parents[1] / "references/l3-dependencies.json"


def probe(config_path):
    pins = json.loads(LOCK.read_text(encoding="utf-8"))
    try:
        config = json.loads(config_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return ["provide a readable local L3 JSON configuration"]
    version = config.get("schema_version") if isinstance(config, dict) else None
    if type(version) is not int or version != 1:
        return ["L3 configuration requires schema_version to be the JSON integer 1"]
    errors = []
    for key, dependency in pins.items():
        setting = config.get(key)
        if not isinstance(setting, str) or not setting.strip():
            errors.append(f"configure {key}")
            continue
        try:
            root = (config_path.absolute().parent / setting).resolve(strict=True)
        except (OSError, RuntimeError, ValueError):
            errors.append(f"unavailable root for {key}")
            continue
        for name, expected in dependency["files"].items():
            try:
                path = (root / name).resolve(strict=True)
                if not path.is_relative_to(root) or not path.is_file():
                    raise ValueError
                data = path.read_bytes().replace(b"\r\n", b"\n")
            except (OSError, RuntimeError, ValueError):
                errors.append(f"{key}: missing or out-of-root file {name}")
                continue
            if hashlib.sha256(data).hexdigest() != expected:
                errors.append(f"{key}: pinned bytes differ for {name}")
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    result = probe(parser.parse_args().config)
    if result:
        print("L3 dependencies unavailable\n" + "\n".join(result), file=sys.stderr)
        sys.exit(2)
    print("L3 dependency files match the pinned baseline")
