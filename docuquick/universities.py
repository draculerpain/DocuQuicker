"""University formatting rules loader and query helpers."""

from __future__ import annotations

import json
import unicodedata
from dataclasses import dataclass
from pathlib import Path

DATA_PATH = Path(__file__).parent / "data" / "universities.json"


def _fold_vn(text: str) -> str:
    """Lowercase and strip Vietnamese diacritics (including đ/Đ) for accent-insensitive search."""
    s = text.lower().replace("đ", "d")
    decomposed = unicodedata.normalize("NFD", s)
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


@dataclass(frozen=True)
class UniversityPreset:
    id: str
    code: str
    name_vi: str
    name_en: str
    region: str  # "north" | "central" | "south" | "national"
    city: str
    margins_cm: dict[str, float]  # left, right, top, bottom
    font_name: str
    body_size_pt: float
    chapter_size_pt: float
    heading1_size_pt: float
    heading2_size_pt: float
    heading3_size_pt: float
    line_spacing: float
    space_before_pt: float
    space_after_pt: float
    first_line_indent_cm: float
    alignment: str  # "justify"
    chapter_align: str  # "center" | "left"
    chapter_uppercase: bool
    page_number_pos: str  # "bottom_center" | "bottom_right" | "top_right" | "top_center"
    header_text: str
    ministry_label: str
    source_type: str  # "verified" | "standard"
    note_vi: str
    note_en: str

    @property
    def display_name(self) -> str:
        return f"{self.code} — {self.name_vi}"

    def search_blob(self) -> str:
        raw = f"{self.code} {self.name_vi} {self.name_en} {self.city}"
        return f"{raw.lower()} {_fold_vn(raw)}"


def load_universities(path: Path | None = None) -> list[UniversityPreset]:
    target = path or DATA_PATH
    with target.open("r", encoding="utf-8") as fh:
        raw = json.load(fh)
    presets: list[UniversityPreset] = []
    for item in raw:
        presets.append(UniversityPreset(**item))
    return presets


def filter_universities(
    universities: list[UniversityPreset],
    query: str = "",
    region: str = "all",
) -> list[UniversityPreset]:
    q = _fold_vn(query.strip())
    result: list[UniversityPreset] = []
    for uni in universities:
        if region != "all" and uni.region != region:
            continue
        if q and q not in uni.search_blob():
            continue
        result.append(uni)
    return result
