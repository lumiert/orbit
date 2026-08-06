from __future__ import annotations

import json
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SYSTEM_CONFIG_PATH = PROJECT_ROOT / "server" / "settings" / "system.json"
DEFAULT_USER_CONFIG_PATH = PROJECT_ROOT / "server" / "settings" / "user.json"


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}

    raw = path.read_text(encoding="utf-8").strip()
    if not raw:
        return {}

    return json.loads(raw)


def load_system_config(path: str | Path | None = None) -> dict[str, Any]:
    config_path = Path(path) if path else DEFAULT_SYSTEM_CONFIG_PATH
    return _load_json(config_path)


def load_user_config(path: str | Path | None = None) -> dict[str, Any]:
    config_path = Path(path) if path else DEFAULT_USER_CONFIG_PATH
    return _load_json(config_path)


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_effective_config(
    system_path: str | Path | None = None,
    user_path: str | Path | None = None,
) -> dict[str, Any]:
    system_config = load_system_config(system_path)
    user_config = load_user_config(user_path)
    return deep_merge(system_config, user_config)


def save_json(path: str | Path, payload: dict[str, Any]) -> Path:
    final_path = Path(path)
    final_path.parent.mkdir(parents=True, exist_ok=True)
    with final_path.open("w", encoding="utf-8") as fp:
        json.dump(payload, fp, indent=2, ensure_ascii=True)
        fp.write("\n")
    return final_path


def set_config_value(config: dict[str, Any], dotted_key: str, value: Any) -> None:
    keys = dotted_key.split(".")
    cursor: dict[str, Any] = config

    for key in keys[:-1]:
        if key not in cursor or not isinstance(cursor[key], dict):
            cursor[key] = {}
        cursor = cursor[key]

    cursor[keys[-1]] = value


def parse_cli_value(raw: str) -> Any:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def get_media_paths(config: dict[str, Any]) -> dict[str, str]:
    paths = config.get("paths", {})
    if not isinstance(paths, dict):
        return {}
    return {str(key): str(value) for key, value in paths.items()}
