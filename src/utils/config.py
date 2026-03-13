from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class Config:
    def __init__(self, default_config_path: Path, user_config_path: Path) -> None:
        self.default_config_path = default_config_path
        self.user_config_path = user_config_path

        self._config = self._load_config()

    def _load_json(self, path: Path) -> dict[str, Any]:
        if not path.exists():
            return {}
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def _merge(self, base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
        result = dict(base)
        for k, v in override.items():
            if (
                k in result
                and isinstance(result[k], dict)
                and isinstance(v, dict)
            ):
                result[k] = self._merge(result[k], v)
            else:
                result[k] = v
        return result

    def _load_config(self) -> dict[str, Any]:
        default = self._load_json(self.default_config_path)
        user = self._load_json(self.user_config_path)
        return self._merge(default, user)

    def get(self, key: str, default: Any = None) -> Any:
        cur: Any = self._config
        for part in key.split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                return default
        return cur

    def set(self, key: str, value: Any) -> None:
        cur: Any = self._config
        parts = key.split(".")
        for part in parts[:-1]:
            if part not in cur or not isinstance(cur[part], dict):
                cur[part] = {}
            cur = cur[part]
        cur[parts[-1]] = value
        self._save()

    def _save(self) -> None:
        self.user_config_path.parent.mkdir(parents=True, exist_ok=True)
        with self.user_config_path.open("w", encoding="utf-8") as f:
            json.dump(self._config, f, indent=2, ensure_ascii=False)
