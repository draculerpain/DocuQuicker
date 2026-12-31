"""User settings persistence for DocuQuick."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any

DEFAULT_SETTINGS_PATH: Path = Path.home() / ".docuquick" / "settings.json"


@dataclass
class AppSettings:
    """Persisted user preferences and default form values."""

    lang: str = "vi"
    dark_mode: bool = False
    last_school_id: str = "hust"
    output_dir: str = ""
    author: str = ""
    advisor: str = ""
    faculty: str = ""
    report_kind: str = "thesis"
    report_lang: str = "vi"
    insert_declaration: bool = False
    insert_advisor_eval: bool = False
    auto_fix_caption_position: bool = True


def _resolve_path(path: Path | None) -> Path:
    return path if path is not None else DEFAULT_SETTINGS_PATH


def load_settings(path: Path | None = None) -> AppSettings:
    """Load settings from JSON, falling back to defaults on errors.

    Unknown keys and values with unexpected types are ignored gracefully.
    """
    target = _resolve_path(path)
    try:
        raw_text = target.read_text(encoding="utf-8")
        data: Any = json.loads(raw_text)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError, ValueError):
        return AppSettings()

    if not isinstance(data, dict):
        return AppSettings()

    defaults = AppSettings()
    kwargs: dict[str, Any] = {}
    for field_info in fields(AppSettings):
        name = field_info.name
        if name not in data:
            continue
        value = data[name]
        default_value = getattr(defaults, name)
        if isinstance(default_value, bool):
            if isinstance(value, bool):
                kwargs[name] = value
        elif isinstance(default_value, str):
            if isinstance(value, str):
                kwargs[name] = value

    return AppSettings(**kwargs)


def save_settings(settings: AppSettings, path: Path | None = None) -> Path:
    """Persist settings as indented UTF-8 JSON, creating parent directories."""
    target = _resolve_path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(asdict(settings), indent=2, ensure_ascii=False) + "\n"
    target.write_text(payload, encoding="utf-8")
    return target
