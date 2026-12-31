"""Core raw-to-official DOCX report formatting engine for DocuQuick."""

from __future__ import annotations

import copy
import io
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Literal

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

from docuquick.universities import UniversityPreset

BlockKind = Literal[
    "front_heading",
    "chapter",
    "heading1",
    "heading2",
    "heading3",
    "caption",
    "ref_heading",
    "ref_item",
    "bullet",
    "body",
    "table",
    "image",
]


@dataclass
class CoverInfo:
    title: str = ""
    author: str = ""
    advisor: str = ""
    faculty: str = ""
    report_kind: str = "thesis"  # "report" | "thesis" | "capstone" | "internship"
    report_lang: str = "vi"  # "vi" | "en"
    report_type: str = ""  # optional explicit override
    logo_path: str | None = None  # optional school logo PNG/JPG shown on both cover pages
    cover_style: str = "double_frame"  # "double_frame" | "single_frame" | "no_frame"
    cover_border_color: str = "1F3A5F"  # 6-char hex color without '#'
    custom_cover_path: str | None = None  # optional .docx cover template from library/user
    city: str = ""  # optional explicit city override for cover footer
    year: int = field(default_factory=lambda: datetime.now().year)


COVER_LABELS: dict[str, dict[str, str]] = {
    "vi": {
        "ministry_default": "BỘ GIÁO DỤC VÀ ĐÀO TẠO",
        "advisor": "Giảng viên hướng dẫn:",
        "author": "Sinh viên thực hiện:",
        "title_fallback": "BÁO CÁO HỌC THUẬT",
        "toc_title": "MỤC LỤC",
        "toc_tip": "(Mẹo: Mở file trong Microsoft Word, nhấn chuột phải vào mục lục → Update Field để cập nhật số trang tự động.)",
        "lot_title": "DANH MỤC BẢNG BIỂU",
        "lof_title": "DANH MỤC HÌNH ẢNH",
        "year_fmt": "{city}, năm {year}",
        "rtype_report": "BÁO CÁO HỌC PHẦN",
        "rtype_thesis": "KHÓA LUẬN TỐT NGHIỆP",
        "rtype_capstone": "ĐỒ ÁN TỐT NGHIỆP",
        "rtype_internship": "BÁO CÁO THỰC TẬP TỐT NGHIỆP",
    },
    "en": {
        "ministry_default": "MINISTRY OF EDUCATION AND TRAINING",
        "advisor": "Supervisor:",
        "author": "Student:",
        "title_fallback": "GRADUATION THESIS",
        "toc_title": "TABLE OF CONTENTS",
        "toc_tip": "(Tip: Open this file in Microsoft Word, right-click the Table of Contents → Update Field to refresh page numbers.)",
        "lot_title": "LIST OF TABLES",
        "lof_title": "LIST OF FIGURES",
        "year_fmt": "{city}, {year}",
        "rtype_report": "ACADEMIC REPORT",
        "rtype_thesis": "GRADUATION THESIS",
        "rtype_capstone": "CAPSTONE PROJECT",
        "rtype_internship": "INTERNSHIP REPORT",
    },
}


def _resolve_ministry_label(preset: UniversityPreset, lang: str) -> str:
    if lang != "en":
        return preset.ministry_label.upper()
    mapping = {
        "BỘ GIÁO DỤC VÀ ĐÀO TẠO": "MINISTRY OF EDUCATION AND TRAINING",
        "ĐẠI HỌC QUỐC GIA HÀ NỘI": "VIETNAM NATIONAL UNIVERSITY, HANOI",
        "ĐẠI HỌC QUỐC GIA TP. HỒ CHÍ MINH": "VIETNAM NATIONAL UNIVERSITY, HO CHI MINH CITY",
        "ĐẠI HỌC ĐÀ NẴNG": "THE UNIVERSITY OF DANANG",
        "ĐẠI HỌC HUẾ": "HUE UNIVERSITY",
        "ĐẠI HỌC THÁI NGUYÊN": "THAI NGUYEN UNIVERSITY",
        "BỘ Y TẾ": "MINISTRY OF HEALTH",
        "BỘ CÔNG THƯƠNG": "MINISTRY OF INDUSTRY AND TRADE",
        "BỘ TÀI CHÍNH": "MINISTRY OF FINANCE",
        "BỘ XÂY DỰNG": "MINISTRY OF CONSTRUCTION",
        "BỘ THÔNG TIN VÀ TRUYỀN THÔNG": "MINISTRY OF INFORMATION AND COMMUNICATIONS",
        "BỘ GIAO THÔNG VẬN TẢI": "MINISTRY OF TRANSPORT",
        "BỘ QUỐC PHÒNG": "MINISTRY OF NATIONAL DEFENCE",
        "BỘ TƯ PHÁP": "MINISTRY OF JUSTICE",
        "BỘ NÔNG NGHIỆP VÀ PTNT": "MINISTRY OF AGRICULTURE AND RURAL DEVELOPMENT",
        "NGÂN HÀNG NHÀ NƯỚC VIỆT NAM": "STATE BANK OF VIETNAM",
    }
    return mapping.get(preset.ministry_label.upper(), COVER_LABELS["en"]["ministry_default"])


def _resolve_city_label(city: str, lang: str) -> str:
    first = city.split("/")[0].strip()
    if first.lower() == "toàn quốc":
        return "Vietnam" if lang == "en" else "Việt Nam"
    if lang == "en":
        en_cities = {
            "Hà Nội": "Hanoi",
            "TP.HCM": "Ho Chi Minh City",
            "Đà Nẵng": "Da Nang",
            "Huế": "Hue",
            "Cần Thơ": "Can Tho",
            "Hải Phòng": "Hai Phong",
            "Nha Trang": "Nha Trang",
            "Khánh Hòa": "Khanh Hoa",
            "Bình Dương": "Binh Duong",
            "Đồng Nai": "Dong Nai",
            "Đắk Lắk": "Dak Lak",
            "Lâm Đồng": "Lam Dong",
            "Thái Nguyên": "Thai Nguyen",
            "Nghệ An": "Nghe An",
            "Thanh Hóa": "Thanh Hoa",
            "Nam Định": "Nam Dinh",
            "Hưng Yên": "Hung Yen",
            "Hải Dương": "Hai Duong",
            "Vĩnh Phúc": "Vinh Phuc",
            "Vĩnh Long": "Vinh Long",
            "Trà Vinh": "Tra Vinh",
            "An Giang": "An Giang",
            "Đồng Tháp": "Dong Thap",
            "Tiền Giang": "Tien Giang",
            "Bạc Liêu": "Bac Lieu",
            "Kiên Giang": "Kien Giang",
            "Bà Rịa - Vũng Tàu": "Ba Ria - Vung Tau",
            "Quảng Ninh": "Quang Ninh",
            "Phú Thọ": "Phu Tho",
            "Quảng Nam": "Quang Nam",
            "Quảng Ngãi": "Quang Ngai",
            "Bình Định": "Binh Dinh",
            "Hà Tĩnh": "Ha Tinh",
            "Phú Yên": "Phu Yen",
            "Sơn La": "Son La",
            "Tuyên Quang": "Tuyen Quang",
        }
        return en_cities.get(first, first)
    return first


@dataclass
class ProcessOptions:
    generate_cover: bool = True
    clean_text: bool = True
    detect_headings: bool = True
    insert_toc: bool = True
    add_page_numbers: bool = True
    auto_renumber_captions: bool = True


@dataclass
class InlineSpan:
    """Represents a preserved inline run (text with formatting, hyperlink, or OMML math XML)."""
    kind: Literal["text", "math"]
    text: str = ""
    bold: bool = False
    italic: bool = False
    underline: bool = False
    url: str | None = None
    math_el: object | None = None


@dataclass
class ExtractedPara:
    text: str
    spans: list[InlineSpan] = field(default_factory=list)


@dataclass
class ProcessResult:
    output_path: Path
    university_code: str
    university_name: str
    paragraphs_count: int = 0
    chapters_count: int = 0
    headings_count: int = 0
    tables_count: int = 0
    images_count: int = 0
    landscape_pages_count: int = 0
    captions_count: int = 0
    references_count: int = 0
    cleaned_issues: int = 0
    renumbered_count: int = 0
    has_math: bool = False
    warnings: list[str] = field(default_factory=list)


# Regex patterns for Vietnamese & English academic report structures
FRONT_HEADING_RE = re.compile(
    r"^(LỜI CẢM ƠN|LỜI NÓI ĐẦU|LỜI CAM ĐOAN|TÓM TẮT|ABSTRACT|ACKNOWLEDGEMENTS?|"
    r"MỤC LỤC|TABLE OF CONTENTS|DANH MỤC TỪ VIẾT TẮT|DANH MỤC HÌNH|DANH MỤC BẢNG|"
    r"LIST OF TABLES|LIST OF FIGURES|LIST OF ABBREVIATIONS)\s*[:.]?\s*$",
    re.IGNORECASE,
)

REF_HEADING_RE = re.compile(
    r"^(TÀI LIỆU THAM KHẢO|DANH MỤC TÀI LIỆU THAM KHẢO|REFERENCES?|BIBLIOGRAPHY)\s*[:.]?\s*$",
    re.IGNORECASE,
)

CHAPTER_RE = re.compile(
    r"^(CHƯƠNG|CHUONG|CHAPTER|PHẦN|PART)\s+([0-9IVXivx]+)\s*[:.\-–]?\s*(.*)$",
    re.IGNORECASE,
)

MAJOR_SECTION_RE = re.compile(
    r"^(MỞ ĐẦU|ĐẶT VẤN ĐỀ|KẾT LUẬN|KẾT LUẬN VÀ KIẾN NGHỊ|KIẾN NGHỊ|"
    r"PHỤ LỤC(\s+[A-Z0-9]+)?|INTRODUCTION|CONCLUSION|APPENDIX(\s+[A-Z0-9]+)?)\s*[:.]?\s*$",
    re.IGNORECASE,
)

H3_RE = re.compile(r"^(\d+\.\d+\.\d+\.\d+)\.?\s+(.+)$")
H2_RE = re.compile(r"^(\d+\.\d+\.\d+)\.?\s+(.+)$")
H1_RE = re.compile(r"^(\d+\.\d+)\.?\s+(.+)$")

CAPTION_RE = re.compile(
    r"^(Bảng|Hình|Biểu đồ|Sơ đồ|Table|Figure|Fig\.?)\s+(\d+(?:\.\d+)*)\s*([:.\-–]?)\s*(.*)$",
    re.IGNORECASE,
)

# Inline cross-reference pattern (e.g. "xem Hình 1.15", "Table 2.3")
INLINE_REF_RE = re.compile(
    r"\b(Bảng|Hình|Biểu đồ|Sơ đồ|Table|Figure|Fig\.?)\s+(\d+(?:\.\d+)*)\b",
    re.IGNORECASE,
)

# Citation bracket pattern (e.g. [1], [2])
CITATION_RE = re.compile(r"\[(\d+)\]")
LEGACY_VN_FONTS = {"vntime", ".vntime", ".vntimeh", "vni-times", "vni-helve", "vni-aptima"}

REF_ITEM_RE = re.compile(r"^\[(\d+)\]\s+.+$")
BULLET_RE = re.compile(r"^[-*•+]\s+(.+)$")


def _caption_family(label: str) -> str:
    low = label.lower().rstrip(".")
    if low in ("bảng", "table"):
        return "tbl"
    return "fig"


def _inspect_source_warnings(input_path: Path) -> tuple[list[str], bool]:
    """Scan .docx for legacy fonts, math equations, footnotes, endnotes, hyperlinks, and VML images."""
    if input_path.suffix.lower() != ".docx":
        return [], False
    warnings: list[str] = []
    has_math = False
    try:
        src = Document(str(input_path))
        body = src.element.body

        legacy: set[str] = set()
        for rf in body.findall(".//" + qn("w:rFonts")):
            for attr in ("w:ascii", "w:hAnsi", "w:cs"):
                val = rf.get(qn(attr))
                if val and val.strip().lower() in LEGACY_VN_FONTS:
                    legacy.add(val.strip())
        if legacy:
            warnings.append(
                f"Phát hiện font bảng mã cũ ({', '.join(sorted(legacy))}) — khuyến nghị chuyển sang Unicode (Times New Roman)."
            )

        ns_m = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
        if body.findall(f".//{ns_m}oMath") or body.findall(f".//{ns_m}oMathPara"):
            has_math = True
            warnings.append(
                "Phát hiện công thức toán (OMML/Math) — cần rà soát lại ký hiệu toán trong file kết quả."
            )

        if body.findall(".//" + qn("w:footnoteReference")) or body.findall(".//" + qn("w:endnoteReference")):
            warnings.append(
                "Phát hiện Footnote/Endnote trong bản gốc — nên kiểm tra lại phần chú thích cuối trang sau khi chuẩn hóa."
            )

        if body.findall(".//" + qn("w:pict")):
            warnings.append(
                "Phát hiện ảnh/đối tượng VML kiểu cũ (<w:pict>) — khuyến nghị chuyển sang ảnh PNG/JPG chèn chuẩn trong Word."
            )

        if body.findall(".//" + qn("w:hyperlink")):
            warnings.append(
                "Phát hiện liên kết (Hyperlink) trong bản gốc — nên kiểm tra lại các đường dẫn bấm được nếu cần giữ nguyên."
            )
    except Exception:
        return [], False
    return warnings, has_math


def _audit_and_renumber(
    classified: list[tuple[BlockKind, object]],
    auto_renumber: bool,
) -> tuple[list[tuple[BlockKind, object]], list[str], int]:
    """Audit heading sequence, captions, placement, dangling refs, and citations.

    When auto_renumber=True, renumbers Hình/Bảng/Figure/Table sequentially per chapter
    AND updates matching in-text cross-references safely.
    """
    warnings: list[str] = []
    renumbered_count = 0

    current_chapter: int | None = None
    # Track captions per (chapter_num, family)
    seq_counters: dict[tuple[int, str], int] = {}
    seen_captions_raw: set[tuple[str, str]] = set()
    seen_captions_final: set[tuple[str, str]] = set()
    # Maps (family, old_num) -> new_num for inline cross-reference updates
    renumber_map: dict[tuple[str, str], str] = {}

    # Track heading numbers per chapter
    heading_seen_by_parent: dict[str, int] = {}
    # Track references
    ref_nums: list[int] = []
    cited_nums: set[int] = set()

    updated: list[tuple[BlockKind, object]] = list(classified)

    for idx, (kind, content) in enumerate(updated):
        if kind == "chapter":
            ch_m = CHAPTER_RE.match(str(content))
            if ch_m:
                num_str = ch_m.group(2)
                if num_str.isdigit():
                    current_chapter = int(num_str)
            continue

        if kind in ("heading1", "heading2", "heading3"):
            h_text = str(content)
            num_m = re.match(r"^(\d+(?:\.\d+)+)\s+", h_text)
            if num_m:
                h_num = num_m.group(1)
                parts = [int(x) for x in h_num.split(".")]
                if len(parts) > 4:
                    warnings.append(f"Đề mục quá 4 cấp (khuyến nghị tối đa 4): {h_num}")
                if current_chapter is not None and parts[0] != current_chapter:
                    warnings.append(
                        f"Đề mục '{h_num}' nằm trong Chương {current_chapter} (sai số chương?)"
                    )
                parent_key = ".".join(str(p) for p in parts[:-1])
                last_num = parts[-1]
                prev = heading_seen_by_parent.get(parent_key)
                if prev is not None and last_num > prev + 1:
                    warnings.append(
                        f"Nhảy số đề mục trong nhóm {parent_key}: từ {parent_key}.{prev} → {h_num}"
                    )
                elif prev is not None and last_num == prev:
                    warnings.append(f"Trùng số đề mục: {h_num}")
                heading_seen_by_parent[parent_key] = last_num
            continue

        if kind == "caption":
            cap_text = str(content)
            m = CAPTION_RE.match(cap_text)
            if m:
                label, old_num, sep, rest = m.group(1), m.group(2), m.group(3), m.group(4)
                fam = _caption_family(label)
                ch_num = current_chapter if current_chapter is not None else 0
                raw_key = (fam, old_num)

                # Detect duplicate raw caption number
                if raw_key in seen_captions_raw:
                    warnings.append(f"Trùng số chú thích: {label} {old_num}")
                seen_captions_raw.add(raw_key)

                # Determine expected sequential number
                counter_key = (ch_num, fam)
                expected_idx = seq_counters.get(counter_key, 0) + 1
                seq_counters[counter_key] = expected_idx
                expected_num = f"{ch_num}.{expected_idx}" if ch_num > 0 else str(expected_idx)

                # Check wrong chapter or jump
                if ch_num > 0 and "." in old_num:
                    old_ch = int(old_num.split(".")[0])
                    if old_ch != ch_num:
                        warnings.append(
                            f"Sai số chương chú thích: '{label} {old_num}' nằm ở Chương {ch_num} (nên là {expected_num})"
                        )
                    elif old_num != expected_num:
                        warnings.append(
                            f"Nhảy số chú thích: '{label} {old_num}' (thứ tự đúng trong Chương {ch_num} là {expected_num})"
                        )
                elif old_num != expected_num:
                    warnings.append(
                        f"Nhảy số chú thích: '{label} {old_num}' (thứ tự đúng là {expected_num})"
                    )

                final_num = expected_num if (auto_renumber and old_num != expected_num) else old_num
                if final_num != old_num:
                    # Only record first mapping if duplicate raw number occurs
                    if raw_key not in renumber_map:
                        renumber_map[raw_key] = final_num
                    sep_out = sep if sep else ":"
                    updated[idx] = ("caption", f"{label} {final_num}{sep_out} {rest}".strip())
                    renumbered_count += 1
                seen_captions_final.add((fam, final_num))

            # Placement check: Table caption after table, Figure caption before image
            prev_kind = updated[idx - 1][0] if idx > 0 else None
            next_kind = updated[idx + 1][0] if idx + 1 < len(updated) else None
            if m and _caption_family(m.group(1)) == "tbl" and prev_kind == "table" and next_kind != "table":
                warnings.append(
                    f"Vị trí chú thích '{m.group(1)} {m.group(2)}' đang nằm DƯỚI bảng (chuẩn học thuật nên đặt TRÊN bảng)."
                )
            elif m and _caption_family(m.group(1)) == "fig" and next_kind == "image" and prev_kind != "image":
                warnings.append(
                    f"Vị trí chú thích '{m.group(1)} {m.group(2)}' đang nằm TRÊN hình (chuẩn học thuật nên đặt DƯỚI hình)."
                )
            continue

        if kind == "table":
            prev_k = updated[idx - 1][0] if idx > 0 else None
            next_k = updated[idx + 1][0] if idx + 1 < len(updated) else None
            if prev_k != "caption" and next_k != "caption":
                warnings.append("Phát hiện bảng biểu chưa có chú thích (Bảng x.y).")
            continue

        if kind == "image":
            prev_k = updated[idx - 1][0] if idx > 0 else None
            next_k = updated[idx + 1][0] if idx + 1 < len(updated) else None
            if prev_k != "caption" and next_k != "caption":
                warnings.append("Phát hiện hình ảnh chưa có chú thích (Hình x.y).")
            continue

        if kind == "ref_item":
            rm = REF_ITEM_RE.match(str(content))
            if rm:
                ref_nums.append(int(rm.group(1)))
            continue

        if kind in ("body", "bullet"):
            for cm in CITATION_RE.finditer(str(content)):
                cited_nums.add(int(cm.group(1)))

    # Second pass: sync inline cross-references & detect dangling references
    if renumber_map or seen_captions_final:
        for idx, (kind, content) in enumerate(updated):
            if kind not in ("body", "bullet"):
                continue
            text = str(content)

            def _replace_ref(match: re.Match[str]) -> str:
                lbl, num = match.group(1), match.group(2)
                fam = _caption_family(lbl)
                if auto_renumber and (fam, num) in renumber_map:
                    return f"{lbl} {renumber_map[(fam, num)]}"
                return match.group(0)

            new_text = INLINE_REF_RE.sub(_replace_ref, text)
            if new_text != text:
                updated[idx] = (kind, new_text)
                text = new_text

            for rm in INLINE_REF_RE.finditer(text):
                lbl, num = rm.group(1), rm.group(2)
                fam = _caption_family(lbl)
                if (fam, num) not in seen_captions_final:
                    warnings.append(f"Tham chiếu chéo không tìm thấy đích: '{lbl} {num}'")

    # Reference list integrity checks
    if ref_nums:
        expected_refs = list(range(1, len(ref_nums) + 1))
        if ref_nums != expected_refs:
            warnings.append(
                f"Số thứ tự Tài liệu tham khảo chưa liên tục: {ref_nums} (chuẩn nên là {expected_refs})"
            )
        ref_set = set(ref_nums)
        missing_cites = sorted(c for c in cited_nums if c not in ref_set)
        if missing_cites:
            warnings.append(
                f"Có trích dẫn chưa có trong Tài liệu tham khảo: {missing_cites}"
            )
    elif cited_nums:
        warnings.append(
            f"Trong bài có trích dẫn {sorted(cited_nums)} nhưng không có mục Tài liệu tham khảo."
        )

    # Deduplicate warnings while preserving order
    dedup_warnings: list[str] = []
    seen_w: set[str] = set()
    for w in warnings:
        if w not in seen_w:
            seen_w.add(w)
            dedup_warnings.append(w)

    return updated, dedup_warnings, renumbered_count


def _set_run_font(run, font_name: str, size_pt: float, bold: bool = False, italic: bool = False, color: tuple[int, int, int] = (0, 0, 0)) -> None:
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor(*color)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), font_name)


def _set_style_font(style, font_name: str, size_pt: float) -> None:
    style.font.name = font_name
    style.font.size = Pt(size_pt)
    style.font.color.rgb = RGBColor(0, 0, 0)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), font_name)


def _configure_section(section, preset: UniversityPreset, landscape: bool = False) -> None:
    if landscape:
        section.orientation = WD_ORIENT.LANDSCAPE
        section.page_width = Cm(29.7)
        section.page_height = Cm(21.0)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.0)
    else:
        section.orientation = WD_ORIENT.PORTRAIT
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.left_margin = Cm(preset.margins_cm["left"])
        section.right_margin = Cm(preset.margins_cm["right"])
        section.top_margin = Cm(preset.margins_cm["top"])
        section.bottom_margin = Cm(preset.margins_cm["bottom"])
    section.header_distance = Cm(1.25)
    section.footer_distance = Cm(1.25)
    section.different_first_page_header_footer = False


def _set_page_number_format(section, fmt: str = "decimal", start: int | None = 1) -> None:
    """Set Word section page numbering format ('decimal' or 'lowerRoman') and optional start value."""
    sect_pr = section._sectPr
    pg_num_type = sect_pr.find(qn("w:pgNumType"))
    if pg_num_type is None:
        pg_num_type = OxmlElement("w:pgNumType")
        sect_pr.append(pg_num_type)
    pg_num_type.set(qn("w:fmt"), fmt)
    if start is not None:
        pg_num_type.set(qn("w:start"), str(start))
    elif qn("w:start") in pg_num_type.attrib:
        del pg_num_type.attrib[qn("w:start")]


def _enable_auto_update_fields(doc: Document) -> None:
    """Tell Microsoft Word / LibreOffice to auto-update PAGE numbers & TOC on open."""
    settings = doc.settings.element
    existing = settings.find(qn("w:updateFields"))
    if existing is None:
        el = OxmlElement("w:updateFields")
        el.set(qn("w:val"), "true")
        settings.append(el)
    else:
        existing.set(qn("w:val"), "true")


def _append_field(paragraph, field_instr: str, font_name: str, size_pt: float, dirty: bool = True) -> None:
    run_begin = paragraph.add_run()
    _set_run_font(run_begin, font_name, size_pt)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    if dirty:
        fld_begin.set(qn("w:dirty"), "true")
    run_begin._r.append(fld_begin)

    run_instr = paragraph.add_run()
    _set_run_font(run_instr, font_name, size_pt)
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {field_instr} "
    run_instr._r.append(instr)

    run_sep = paragraph.add_run()
    _set_run_font(run_sep, font_name, size_pt)
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    run_sep._r.append(fld_sep)

    run_val = paragraph.add_run("1")
    _set_run_font(run_val, font_name, size_pt)

    run_end = paragraph.add_run()
    _set_run_font(run_end, font_name, size_pt)
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run_end._r.append(fld_end)


def _apply_page_number(section, preset: UniversityPreset, suppress: bool = False) -> None:
    section.header.is_linked_to_previous = False
    section.footer.is_linked_to_previous = False

    for p in list(section.header.paragraphs):
        p.text = ""
    for p in list(section.footer.paragraphs):
        p.text = ""

    if suppress:
        return

    pos = preset.page_number_pos
    if pos.startswith("top_"):
        target = section.header.paragraphs[0]
    else:
        target = section.footer.paragraphs[0]

    if pos.endswith("_right"):
        target.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    elif pos.endswith("_left"):
        target.alignment = WD_ALIGN_PARAGRAPH.LEFT
    else:
        target.alignment = WD_ALIGN_PARAGRAPH.CENTER

    _append_field(target, "PAGE", preset.font_name, max(10.0, preset.body_size_pt - 2))


def _set_page_border(section, style: str = "double_frame", color_hex: str = "1F3A5F") -> None:
    """Add a Word built-in page border around the cover page according to cover_style."""
    sect_pr = section._sectPr
    existing = sect_pr.find(qn("w:pgBorders"))
    if existing is not None:
        sect_pr.remove(existing)
    if style == "no_frame":
        return
    clean_hex = color_hex.strip().lstrip("#").upper()
    if not re.fullmatch(r"[0-9A-F]{6}", clean_hex):
        clean_hex = "1F3A5F"
    style_map = {
        "double_frame": ("double", "8"),
        "single_frame": ("single", "12"),
        "thick_thin": ("thickThinSmallGap", "18"),
        "triple": ("triple", "8"),
        "wave": ("wave", "12"),
        "threeDEmboss": ("threeDEmboss", "18"),
    }
    b_val, b_sz = style_map.get(style, ("double", "8"))
    borders = parse_xml(
        f'<w:pgBorders {nsdecls("w")} w:offsetFrom="page" w:display="firstPage">'
        f'<w:top w:val="{b_val}" w:sz="{b_sz}" w:space="24" w:color="{clean_hex}"/>'
        f'<w:left w:val="{b_val}" w:sz="{b_sz}" w:space="24" w:color="{clean_hex}"/>'
        f'<w:bottom w:val="{b_val}" w:sz="{b_sz}" w:space="24" w:color="{clean_hex}"/>'
        f'<w:right w:val="{b_val}" w:sz="{b_sz}" w:space="24" w:color="{clean_hex}"/>'
        "</w:pgBorders>"
    )
    # Insert w:pgBorders in schema-valid order (right after w:pgMar, before w:cols/w:docGrid)
    pg_mar = sect_pr.find(qn("w:pgMar"))
    if pg_mar is not None:
        pg_mar.addnext(borders)
    else:
        sect_pr.append(borders)


def _clear_page_border(section) -> None:
    sect_pr = section._sectPr
    existing = sect_pr.find(qn("w:pgBorders"))
    if existing is not None:
        sect_pr.remove(existing)


def _clean_text(text: str) -> tuple[str, int]:
    """Normalize whitespace, tabs, and common Vietnamese punctuation spacing."""
    fixes = 0
    original = text

    # Replace non-breaking spaces and tabs
    text = text.replace("\u00a0", " ").replace("\t", " ")
    # Collapse repeated spaces
    new_text = re.sub(r" {2,}", " ", text)
    if new_text != text:
        fixes += 1
        text = new_text

    # Remove space before punctuation: , . ; : ! ? ) ]
    new_text = re.sub(r"\s+([,.;:!?\)\]])", r"\1", text)
    if new_text != text:
        fixes += 1
        text = new_text

    # Remove space after opening brackets: ( [
    new_text = re.sub(r"([\(\[])\s+", r"\1", text)
    if new_text != text:
        fixes += 1
        text = new_text

    text = text.strip()
    if text != original.strip() and fixes == 0:
        fixes += 1
    return text, fixes


def _classify_line(line: str, in_references: bool) -> tuple[BlockKind, str]:
    # Strip basic Markdown heading markers (# ## ###)
    md_match = re.match(r"^(#{1,4})\s+(.+)$", line)
    if md_match:
        level = len(md_match.group(1))
        content = md_match.group(2).strip()
        if level == 1:
            return "chapter", content
        if level == 2:
            return "heading1", content
        if level == 3:
            return "heading2", content
        return "heading3", content

    if REF_HEADING_RE.match(line):
        return "ref_heading", line.rstrip(":.").strip()

    if in_references and (REF_ITEM_RE.match(line) or len(line) > 20):
        return "ref_item", line

    if FRONT_HEADING_RE.match(line):
        return "front_heading", line.rstrip(":.").strip()

    ch_match = CHAPTER_RE.match(line)
    if ch_match:
        label, num, rest = ch_match.group(1), ch_match.group(2), ch_match.group(3).strip()
        formatted = f"{label.upper()} {num.upper()}: {rest}" if rest else f"{label.upper()} {num.upper()}"
        return "chapter", formatted

    if MAJOR_SECTION_RE.match(line):
        return "chapter", line.rstrip(":.").strip()

    h3_match = H3_RE.match(line)
    if h3_match and len(line) < 160:
        return "heading3", f"{h3_match.group(1)} {h3_match.group(2).strip()}"

    h2_match = H2_RE.match(line)
    if h2_match and len(line) < 160:
        return "heading2", f"{h2_match.group(1)} {h2_match.group(2).strip()}"

    h1_match = H1_RE.match(line)
    if h1_match and len(line) < 160:
        return "heading1", f"{h1_match.group(1)} {h1_match.group(2).strip()}"

    if CAPTION_RE.match(line) and len(line) < 200:
        return "caption", line

    b_match = BULLET_RE.match(line)
    if b_match:
        return "bullet", b_match.group(1).strip()

    return "body", line


def _extract_images_from_para(para_el, src_doc: Document) -> list[tuple[bytes, float | None, float | None]]:
    """Extract embedded images (bytes, width_cm, height_cm) from a w:p element."""
    images: list[tuple[bytes, float | None, float | None]] = []
    emu_per_cm = 360000.0
    ns_a = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    ns_r = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    ns_wp = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"

    # Check inline and anchor drawings
    for drawing in para_el.findall(".//" + qn("w:drawing")):
        width_cm: float | None = None
        height_cm: float | None = None
        extent = drawing.find(f".//{ns_wp}extent")
        if extent is not None:
            cx = extent.get("cx")
            cy = extent.get("cy")
            if cx and cy:
                try:
                    width_cm = int(cx) / emu_per_cm
                    height_cm = int(cy) / emu_per_cm
                except ValueError:
                    pass
        for blip in drawing.findall(f".//{ns_a}blip"):
            r_id = blip.get(f"{ns_r}embed")
            if r_id and r_id in src_doc.part.related_parts:
                part = src_doc.part.related_parts[r_id]
                blob = part.blob
                if blob:
                    images.append((blob, width_cm, height_cm))
    return images


def _is_rpr_flag_on(rpr, tag_name: str) -> bool:
    if rpr is None:
        return False
    el = rpr.find(qn(tag_name))
    if el is None:
        return False
    val = el.get(qn("w:val"))
    if val is None:
        return True
    return val.lower() not in ("0", "false", "none", "off")


def _extract_rich_para(para_el, src_doc: Document) -> ExtractedPara:
    """Extract ordered plain text plus inline runs (bold/italic/underline), hyperlinks, and OMML math."""
    ns_m = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
    ns_r = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    t_tag = qn("w:t")
    r_tag = qn("w:r")
    rpr_tag = qn("w:rPr")
    hl_tag = qn("w:hyperlink")
    spans: list[InlineSpan] = []
    parts: list[str] = []

    def handle_run(r_el, url: str | None = None) -> None:
        rpr = r_el.find(rpr_tag)
        bold = _is_rpr_flag_on(rpr, "w:b")
        italic = _is_rpr_flag_on(rpr, "w:i")
        underline = _is_rpr_flag_on(rpr, "w:u")
        txt = "".join(t.text or "" for t in r_el.findall(t_tag))
        if txt:
            parts.append(txt)
            spans.append(
                InlineSpan(
                    kind="text",
                    text=txt,
                    bold=bold,
                    italic=italic,
                    underline=underline,
                    url=url,
                )
            )

    for child in para_el:
        if child.tag == r_tag:
            handle_run(child, url=None)
        elif child.tag == hl_tag:
            rid = child.get(f"{ns_r}id")
            url: str | None = None
            if rid and rid in src_doc.part.rels:
                rel = src_doc.part.rels[rid]
                if getattr(rel, "is_external", False):
                    url = str(rel.target_ref)
            for sub in child.findall(r_tag):
                handle_run(sub, url=url)
        elif child.tag in (f"{ns_m}oMath", f"{ns_m}oMathPara"):
            spans.append(InlineSpan(kind="math", math_el=copy.deepcopy(child)))

    return ExtractedPara(text="".join(parts), spans=spans)


def _append_clickable_hyperlink(paragraph, text: str, url: str, font_name: str, size_pt: float, bold: bool = False, italic: bool = False) -> None:
    from docx.opc.constants import RELATIONSHIP_TYPE as RT

    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)

    new_run = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    rfonts = OxmlElement("w:rFonts")
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), font_name)
    rpr.append(rfonts)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(round(size_pt * 2))))
    rpr.append(sz)
    sz_cs = OxmlElement("w:szCs")
    sz_cs.set(qn("w:val"), str(int(round(size_pt * 2))))
    rpr.append(sz_cs)
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "1D4ED8")
    rpr.append(color)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rpr.append(u)
    if bold:
        rpr.append(OxmlElement("w:b"))
    if italic:
        rpr.append(OxmlElement("w:i"))
    new_run.append(rpr)
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def _render_rich_spans(paragraph, spans: list[InlineSpan], font_name: str, size_pt: float) -> None:
    for sp in spans:
        if sp.kind == "math" and sp.math_el is not None:
            paragraph._p.append(copy.deepcopy(sp.math_el))
        elif sp.kind == "text" and sp.text:
            if sp.url:
                _append_clickable_hyperlink(
                    paragraph, sp.text, sp.url, font_name, size_pt, bold=sp.bold, italic=sp.italic
                )
            else:
                run = paragraph.add_run(sp.text)
                _set_run_font(run, font_name, size_pt, bold=sp.bold, italic=sp.italic)
                if sp.underline:
                    run.underline = True


def _extract_blocks(input_path: Path) -> list[tuple[str, object]]:
    """Extract ordered ('text', ExtractedPara|str), ('image', tuple), and ('table', list[list[str]]) items."""
    suffix = input_path.suffix.lower()
    if suffix == ".doc":
        raise ValueError(
            "Không hỗ trợ định dạng cũ .doc (Word 97-2003). Vui lòng mở bằng Microsoft Word và chọn Save As → .docx trước."
        )

    items: list[tuple[str, object]] = []

    if suffix == ".docx":
        try:
            src = Document(str(input_path))
        except Exception as exc:
            raise ValueError(
                f"Không thể đọc tệp .docx (tệp có thể bị hỏng hoặc đổi đuôi từ định dạng khác): {exc}"
            ) from exc
        # Walk document body in true XML order so tables & images remain in place.
        t_tag = ".//" + qn("w:t")
        for child in src.element.body.iterchildren():
            tag = child.tag.split("}")[-1]
            if tag == "p":
                imgs = _extract_images_from_para(child, src)
                for img in imgs:
                    items.append(("image", img))
                rich = _extract_rich_para(child, src)
                if rich.text or any(sp.kind == "math" for sp in rich.spans) or not imgs:
                    items.append(("text", rich))
            elif tag == "tbl":
                rows_data: list[list[str]] = []
                for tr in child.findall(qn("w:tr")):
                    row_cells: list[str] = []
                    for tc in tr.findall(qn("w:tc")):
                        cell_parts = [
                            "".join(node.text or "" for node in p.findall(t_tag)).strip()
                            for p in tc.findall(qn("w:p"))
                        ]
                        cell_text = " ".join(part for part in cell_parts if part)
                        row_cells.append(cell_text)
                    if row_cells:
                        rows_data.append(row_cells)
                if rows_data:
                    items.append(("table", rows_data))
    else:
        raw_text = input_path.read_text(encoding="utf-8", errors="replace")
        for line in raw_text.splitlines():
            items.append(("text", line))

    return items


def _render_single_cover(
    doc: Document,
    preset: UniversityPreset,
    cover: CoverInfo,
    title_fallback: str,
) -> None:
    """Render one official Vietnamese academic cover page (reused identically for outer & inner cover)."""
    lang = cover.report_lang if cover.report_lang in COVER_LABELS else "vi"
    labels = COVER_LABELS[lang]
    font = preset.font_name

    def add_centered(text: str, size: float, bold: bool = False, italic: bool = False, before: float = 0, after: float = 6, color=(0, 0, 0)):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = p.paragraph_format
        pf.space_before = Pt(before)
        pf.space_after = Pt(after)
        pf.line_spacing = 1.25
        pf.first_line_indent = Cm(0)
        run = p.add_run(text)
        _set_run_font(run, font, size, bold=bold, italic=italic, color=color)
        return p

    school_display = preset.name_en.upper() if lang == "en" else preset.name_vi.upper()
    add_centered(_resolve_ministry_label(preset, lang), 13, bold=False, after=4)
    add_centered(school_display, 14, bold=True, after=4, color=(0, 0, 0))
    if cover.faculty.strip():
        add_centered(cover.faculty.strip().upper(), 13, bold=True, after=2)

    # Optional school logo centered right below the header
    logo_ok = False
    if cover.logo_path:
        lp = Path(cover.logo_path)
        if lp.is_file():
            try:
                p_logo = doc.add_paragraph()
                p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_logo.paragraph_format.space_before = Pt(12)
                p_logo.paragraph_format.space_after = Pt(12)
                p_logo.paragraph_format.first_line_indent = Cm(0)
                p_logo.add_run().add_picture(str(lp), height=Cm(2.8))
                logo_ok = True
            except Exception:
                logo_ok = False

    if not logo_ok:
        add_centered("───────────  ✦  ───────────", 11, after=36, color=(0, 0, 0))
    else:
        add_centered("───────────  ✦  ───────────", 10, after=20, color=(0, 0, 0))

    rtype_key = f"rtype_{cover.report_kind}"
    report_type_text = cover.report_type.strip() or labels.get(rtype_key, labels["rtype_thesis"])
    add_centered(report_type_text.upper(), 16, bold=True, before=16, after=14)

    report_title = cover.title.strip() or title_fallback.strip() or labels["title_fallback"]
    add_centered(report_title.upper(), 20, bold=True, before=10, after=36, color=(0, 0, 0))

    # Info block centered-left using clean borderless table
    table = doc.add_table(rows=0, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    info_rows = []
    if cover.advisor.strip():
        info_rows.append((labels["advisor"], cover.advisor.strip()))
    if cover.author.strip():
        info_rows.append((labels["author"], cover.author.strip()))
    if not info_rows:
        info_rows.append((labels["author"], "........................................"))
        info_rows.append((labels["advisor"], "........................................"))

    for label, val in info_rows:
        row = table.add_row()
        c0, c1 = row.cells[0], row.cells[1]
        c0.width = Cm(5.5)
        c1.width = Cm(8.5)
        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_after = Pt(8)
        r0 = p0.add_run(label)
        _set_run_font(r0, font, 13, bold=True)
        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_after = Pt(8)
        r1 = p1.add_run(val)
        _set_run_font(r1, font, 13, bold=False)

    # Remove table borders
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="none"/><w:left w:val="none"/>'
        '<w:bottom w:val="none"/><w:right w:val="none"/>'
        '<w:insideH w:val="none"/><w:insideV w:val="none"/>'
        "</w:tblBorders>"
    )
    tbl_pr.append(borders)

    # Location & year are pinned to the bottom via cover section footer


def _add_cover_page(doc: Document, preset: UniversityPreset, cover: CoverInfo, title_fallback: str) -> None:
    """Create both outer cover (Mặt 1) and inner cover (Mặt 2) identically with borders & no page numbers."""
    sec = doc.sections[0]
    _configure_section(sec, preset)
    _set_page_border(
        sec,
        style=getattr(cover, "cover_style", "double_frame"),
        color_hex=getattr(cover, "cover_border_color", "1F3A5F"),
    )
    sec.footer.is_linked_to_previous = False
    for p in list(sec.footer.paragraphs):
        p.text = ""
    fp = sec.footer.paragraphs[0] if sec.footer.paragraphs else sec.footer.add_paragraph()
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fp.paragraph_format.space_before = Pt(0)
    fp.paragraph_format.space_after = Pt(0)
    lang = cover.report_lang if cover.report_lang in COVER_LABELS else "vi"
    labels = COVER_LABELS[lang]
    city_label = cover.city.strip() or _resolve_city_label(preset.city, lang)
    fr = fp.add_run(labels["year_fmt"].format(city=city_label, year=cover.year))
    _set_run_font(fr, preset.font_name, 13, bold=True, color=(0, 0, 0))
    _apply_page_number(sec, preset, suppress=True)

    # Mặt 1 — Trang bìa chính
    _render_single_cover(doc, preset, cover, title_fallback)
    # Mặt 2 — Trang bìa phụ (giống hệt Mặt 1)
    doc.add_page_break()
    _render_single_cover(doc, preset, cover, title_fallback)


def _style_table(doc: Document, rows_data: list[list[str]], preset: UniversityPreset) -> None:
    if not rows_data:
        return
    num_cols = max(len(r) for r in rows_data)
    table = doc.add_table(rows=len(rows_data), cols=num_cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Clean academic borders
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="6" w:color="334155"/>'
        '<w:bottom w:val="single" w:sz="6" w:color="334155"/>'
        '<w:left w:val="single" w:sz="4" w:color="94A3B8"/>'
        '<w:right w:val="single" w:sz="4" w:color="94A3B8"/>'
        '<w:insideH w:val="single" w:sz="4" w:color="CBD5E1"/>'
        '<w:insideV w:val="single" w:sz="4" w:color="CBD5E1"/>'
        "</w:tblBorders>"
    )
    tbl_pr.append(borders)

    font_size = max(10.0, preset.body_size_pt - 1.5)
    for r_idx, row_vals in enumerate(rows_data):
        row = table.rows[r_idx]
        tr_pr = row._tr.get_or_add_trPr()
        # Never slice a single table row across two pages
        tr_pr.append(OxmlElement("w:cantSplit"))
        # Repeat header row on every page if table spans multiple pages
        if r_idx == 0:
            tr_pr.append(OxmlElement("w:tblHeader"))
        for c_idx in range(num_cols):
            val = row_vals[c_idx] if c_idx < len(row_vals) else ""
            cell = row.cells[c_idx]
            # Header shading
            if r_idx == 0:
                shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="EEF2F6"/>')
                cell._tc.get_or_add_tcPr().append(shading)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.first_line_indent = Cm(0)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if r_idx == 0 else WD_ALIGN_PARAGRAPH.LEFT
            run = p.add_run(val)
            _set_run_font(run, preset.font_name, font_size, bold=(r_idx == 0))


def _should_use_landscape(image_payload: tuple[bytes, float | None, float | None], preset: UniversityPreset) -> bool:
    """Decide whether an image is wide enough to deserve its own Landscape page."""
    _blob, orig_w, orig_h = image_payload
    if not orig_w or not orig_h or orig_h <= 0:
        return False
    aspect = orig_w / orig_h
    portrait_printable_w = 21.0 - preset.margins_cm["left"] - preset.margins_cm["right"]
    return aspect >= 1.9 and orig_w >= portrait_printable_w * 0.95


def _should_table_use_landscape(rows_data: list[list[str]]) -> bool:
    """Tables with 6 or more columns get cramped in Portrait A4; rotate to Landscape."""
    if not rows_data:
        return False
    return max(len(r) for r in rows_data) >= 6


def _style_image(
    doc: Document,
    image_payload: tuple[bytes, float | None, float | None],
    preset: UniversityPreset,
    keep_with_next: bool = False,
    landscape: bool = False,
    warnings_out: list[str] | None = None,
) -> bool:
    """Embed image centered with optimal readable sizing inside Portrait or Landscape margins.

    Returns True on success, False if the image blob is unsupported/corrupt (falls back safely).
    """
    blob, orig_w, orig_h = image_payload
    if landscape:
        printable_w = 29.7 - 2.5 - 2.5 - 0.6  # 24.1 cm usable width
        max_h = 13.5  # leave generous room for caption on the same page
        optimal_min_w = 18.0
    else:
        printable_w = max(8.0, 21.0 - preset.margins_cm["left"] - preset.margins_cm["right"] - 0.4)
        max_h = 18.0
        optimal_min_w = 10.0

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(10 if landscape else 8)
    pf.space_after = Pt(6 if keep_with_next else 8)
    pf.first_line_indent = Cm(0)
    pf.line_spacing = 1.0
    pf.keep_with_next = keep_with_next

    stream = io.BytesIO(blob)
    run = p.add_run()
    try:
        if orig_w and orig_h and orig_w > 0 and orig_h > 0:
            target_w = orig_w
            target_h = orig_h

            # Upscale small (non-icon) images gently for crisp readability (max 1.8x)
            if 2.5 <= target_w < optimal_min_w:
                up_scale = min(1.8, optimal_min_w / target_w, max_h / target_h, printable_w / target_w)
                target_w *= up_scale
                target_h *= up_scale

            # Downscale oversized images so they never overflow margins or split with caption
            if target_w > printable_w or target_h > max_h:
                down_scale = min(printable_w / target_w, max_h / target_h)
                target_w *= down_scale
                target_h *= down_scale

            run.add_picture(stream, width=Cm(target_w), height=Cm(target_h))
        else:
            run.add_picture(stream, width=Cm(min(13.5, printable_w)))
        return True
    except Exception as exc:
        _set_run_font(
            run,
            preset.font_name,
            max(10.0, preset.body_size_pt - 1),
            italic=True,
            color=(180, 83, 9),
        )
        run.text = "[⚠ Không thể nhúng hình ảnh tự động — vui lòng kiểm tra lại định dạng ảnh gốc (PNG/JPG).]"
        if warnings_out is not None:
            warnings_out.append(f"Bỏ qua 1 ảnh lỗi hoặc định dạng không hỗ trợ (VD: EMF/WMF/WEBP): {exc}")
        return False


def _insert_caption_list(
    doc: Document,
    preset: UniversityPreset,
    title: str,
    entries: list[tuple[str, int]],
) -> None:
    """Insert List of Tables / List of Figures with right-aligned dot leaders & page numbers."""
    from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER

    if not entries:
        return
    printable_w = max(12.0, 21.0 - preset.margins_cm["left"] - preset.margins_cm["right"])
    doc.add_page_break()
    heading = doc.add_paragraph()
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    heading.paragraph_format.space_before = Pt(6)
    heading.paragraph_format.space_after = Pt(12)
    heading.paragraph_format.first_line_indent = Cm(0)
    r = heading.add_run(title)
    _set_run_font(r, preset.font_name, preset.chapter_size_pt, bold=True, color=(0, 0, 0))

    for cap, est_page in entries:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf = p.paragraph_format
        pf.first_line_indent = Cm(0)
        pf.space_before = Pt(0)
        pf.space_after = Pt(4)
        pf.line_spacing = 1.25
        pf.tab_stops.add_tab_stop(Cm(printable_w), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        rc = p.add_run(cap)
        _set_run_font(rc, preset.font_name, preset.body_size_pt)
        rt = p.add_run("\t")
        _set_run_font(rt, preset.font_name, preset.body_size_pt)
        rp = p.add_run(str(est_page))
        _set_run_font(rp, preset.font_name, preset.body_size_pt)


def _insert_toc_block(
    doc: Document,
    preset: UniversityPreset,
    lang: str = "vi",
    toc_entries: list[tuple[int, str, int]] | None = None,
) -> None:
    """Insert a native Word TOC field pre-populated with dot-leader entries & page estimates.

    If opened in Microsoft Word, updateFields=true refreshes page numbers automatically.
    If viewed in lightweight readers (QuickLook, Google Docs, mobile), the TOC is still visible!
    """
    from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER

    labels = COVER_LABELS[lang if lang in COVER_LABELS else "vi"]
    printable_w = max(12.0, 21.0 - preset.margins_cm["left"] - preset.margins_cm["right"])

    heading = doc.add_paragraph()
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    heading.paragraph_format.space_before = Pt(6)
    heading.paragraph_format.space_after = Pt(12)
    heading.paragraph_format.first_line_indent = Cm(0)
    r = heading.add_run(labels["toc_title"])
    _set_run_font(r, preset.font_name, preset.chapter_size_pt, bold=True, color=(0, 0, 0))

    entries = toc_entries or []
    if not entries:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_after = Pt(8)
        _append_field(p, 'TOC \\o "1-3" \\h \\z \\u', preset.font_name, preset.body_size_pt)
    else:
        for i, (level, title, est_page) in enumerate(entries):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            pf = p.paragraph_format
            pf.left_indent = Cm(max(0, level - 1) * 0.65)
            pf.first_line_indent = Cm(0)
            pf.space_before = Pt(4 if level == 1 else 1)
            pf.space_after = Pt(2)
            pf.line_spacing = 1.2
            pf.tab_stops.add_tab_stop(Cm(printable_w), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)

            if i == 0:
                r_begin = p.add_run()
                _set_run_font(r_begin, preset.font_name, preset.body_size_pt)
                fc_begin = OxmlElement("w:fldChar")
                fc_begin.set(qn("w:fldCharType"), "begin")
                fc_begin.set(qn("w:dirty"), "true")
                r_begin._r.append(fc_begin)

                r_instr = p.add_run()
                _set_run_font(r_instr, preset.font_name, preset.body_size_pt)
                it = OxmlElement("w:instrText")
                it.set(qn("xml:space"), "preserve")
                it.text = ' TOC \\o "1-3" \\h \\z \\u '
                r_instr._r.append(it)

                r_sep = p.add_run()
                _set_run_font(r_sep, preset.font_name, preset.body_size_pt)
                fc_sep = OxmlElement("w:fldChar")
                fc_sep.set(qn("w:fldCharType"), "separate")
                r_sep._r.append(fc_sep)

            is_bold = level == 1
            r_title = p.add_run(title)
            _set_run_font(r_title, preset.font_name, preset.body_size_pt, bold=is_bold)
            r_tab = p.add_run("\t")
            _set_run_font(r_tab, preset.font_name, preset.body_size_pt)
            r_pg = p.add_run(str(est_page))
            _set_run_font(r_pg, preset.font_name, preset.body_size_pt, bold=is_bold)

            if i == len(entries) - 1:
                r_end = p.add_run()
                _set_run_font(r_end, preset.font_name, preset.body_size_pt)
                fc_end = OxmlElement("w:fldChar")
                fc_end.set(qn("w:fldCharType"), "end")
                r_end._r.append(fc_end)

    note = doc.add_paragraph()
    note.paragraph_format.first_line_indent = Cm(0)
    note.paragraph_format.space_before = Pt(8)
    note.paragraph_format.space_after = Pt(12)
    rn = note.add_run(labels["toc_tip"])
    _set_run_font(rn, preset.font_name, max(10.0, preset.body_size_pt - 2), italic=True, color=(100, 116, 139))


def _estimate_toc_entries(
    body_items: list[tuple[BlockKind, object]],
    preset: UniversityPreset,
) -> tuple[list[tuple[int, str, int]], list[tuple[str, int]], list[tuple[str, int]]]:
    """Build estimated page entries for TOC, List of Tables, and List of Figures."""
    entries: list[tuple[int, str, int]] = []
    tbl_entries: list[tuple[str, int]] = []
    fig_entries: list[tuple[str, int]] = []
    cur_page = 1
    lines_on_page = 0
    usable_h_cm = 29.7 - preset.margins_cm["top"] - preset.margins_cm["bottom"]
    line_h_cm = (preset.body_size_pt * preset.line_spacing) / 28.35
    max_lines = max(18, int(usable_h_cm / max(0.35, line_h_cm)))
    first_chapter_seen = False

    for kind, content in body_items:
        if kind == "chapter":
            if first_chapter_seen:
                cur_page += 1
                lines_on_page = 0
            first_chapter_seen = True
            display = str(content).upper() if preset.chapter_uppercase else str(content)
            entries.append((1, display, cur_page))
            lines_on_page += 2
        elif kind == "ref_heading":
            cur_page += 1
            lines_on_page = 0
            entries.append((1, str(content).upper(), cur_page))
            lines_on_page += 2
        elif kind == "heading1":
            entries.append((2, str(content), cur_page))
            lines_on_page += 2
        elif kind == "heading2":
            entries.append((3, str(content), cur_page))
            lines_on_page += 1
        elif kind == "caption":
            cap_str = str(content)
            mc = CAPTION_RE.match(cap_str)
            if mc:
                if _caption_family(mc.group(1)) == "tbl":
                    tbl_entries.append((cap_str, cur_page))
                else:
                    fig_entries.append((cap_str, cur_page))
            lines_on_page += 1
        elif kind == "table":
            rows = len(content) if isinstance(content, list) else 3
            if isinstance(content, list) and _should_table_use_landscape(content):
                cur_page += 1
                lines_on_page = max_lines
            else:
                lines_on_page += max(3, rows + 1)
        elif kind == "image":
            if isinstance(content, tuple) and _should_use_landscape(content, preset):
                cur_page += 1
                lines_on_page = max_lines
            else:
                lines_on_page += 12
        else:
            chars = len(str(content))
            lines_on_page += max(1, (chars + 78) // 79)

        while lines_on_page >= max_lines:
            cur_page += 1
            lines_on_page -= max_lines

    return entries, tbl_entries, fig_entries


def default_output_path(input_path: Path, output_dir: Path | None = None, uni_code: str = "") -> Path:
    suffix_tag = f"_{uni_code}" if uni_code else "_chuan"
    target_dir = output_dir if output_dir else input_path.parent
    target_dir.mkdir(parents=True, exist_ok=True)
    return target_dir / f"{input_path.stem}{suffix_tag}.docx"


def process_report(
    input_path: Path,
    preset: UniversityPreset,
    output_path: Path | None = None,
    cover: CoverInfo | None = None,
    options: ProcessOptions | None = None,
) -> ProcessResult:
    """Transform a raw .docx / .txt / .md report into an official university-formatted .docx."""
    opts = options or ProcessOptions()
    cov = cover or CoverInfo()
    out_path = output_path or default_output_path(input_path, uni_code=preset.code)

    raw_items = _extract_blocks(input_path)
    doc = Document()
    _enable_auto_update_fields(doc)

    # Configure base Normal style
    _set_style_font(doc.styles["Normal"], preset.font_name, preset.body_size_pt)
    for level in (1, 2, 3):
        st_name = f"Heading {level}"
        if st_name in doc.styles:
            _set_style_font(doc.styles[st_name], preset.font_name, preset.body_size_pt)

    result = ProcessResult(
        output_path=out_path,
        university_code=preset.code,
        university_name=preset.name_vi,
    )

    src_warnings, has_math = _inspect_source_warnings(input_path)
    result.warnings.extend(src_warnings)
    result.has_math = has_math

    # Pre-classify text lines while retaining inline rich spans (bold/italic/underline/hyperlinks/OMML math)
    classified: list[tuple[BlockKind, object]] = []
    rich_spans_by_idx: dict[int, list[InlineSpan]] = {}
    in_refs = False
    for item_type, payload in raw_items:
        if item_type == "table":
            classified.append(("table", payload))
            continue
        if item_type == "image":
            classified.append(("image", payload))
            continue

        para_spans: list[InlineSpan] = []
        if isinstance(payload, ExtractedPara):
            raw_line = payload.text
            para_spans = payload.spans
        else:
            raw_line = str(payload)

        has_math_span = any(sp.kind == "math" for sp in para_spans)
        if not raw_line.strip() and not has_math_span:
            result.cleaned_issues += 1 if opts.clean_text else 0
            continue

        line = raw_line
        if opts.clean_text and raw_line:
            line, fixes = _clean_text(raw_line)
            result.cleaned_issues += fixes
        else:
            line = raw_line.strip()

        if not line and not has_math_span:
            continue

        if opts.detect_headings and line:
            kind, normalized = _classify_line(line, in_references=in_refs)
            if kind == "ref_heading":
                in_refs = True
            elif kind == "chapter" and in_refs:
                in_refs = False
        else:
            kind, normalized = "body", line

        cur_idx = len(classified)
        classified.append((kind, normalized))
        if para_spans and kind in ("body", "bullet"):
            has_style = any(sp.bold or sp.italic or sp.underline or sp.url or sp.kind == "math" for sp in para_spans)
            if has_style:
                rich_spans_by_idx[cur_idx] = para_spans

    # Track original text before audit so we only use preserved rich spans when text wasn't rewritten by renumbering
    pre_audit_texts = {i: str(classified[i][1]) for i in rich_spans_by_idx}

    # Run smart academic integrity audit & optional caption/cross-reference auto-renumbering
    if opts.detect_headings:
        classified, audit_warnings, renumbered = _audit_and_renumber(
            classified,
            auto_renumber=opts.auto_renumber_captions,
        )
        result.warnings.extend(audit_warnings)
        result.renumbered_count = renumbered

    # Drop cached rich spans only if cross-ref renumbering modified the paragraph text
    for i in list(rich_spans_by_idx.keys()):
        if str(classified[i][1]) != pre_audit_texts[i] and not any(
            sp.kind == "math" for sp in rich_spans_by_idx[i]
        ):
            del rich_spans_by_idx[i]

    # Attach rich spans to front/body slices cleanly
    rich_front: dict[int, list[InlineSpan]] = {}
    rich_body: dict[int, list[InlineSpan]] = {}

    # Determine if there are front-matter items (before first chapter)
    first_chapter_idx = next(
        (i for i, (k, _) in enumerate(classified) if k in ("chapter", "ref_heading")),
        len(classified),
    )
    front_items = classified[:first_chapter_idx]
    body_items = classified[first_chapter_idx:]
    for i, sp in rich_spans_by_idx.items():
        if i < first_chapter_idx:
            rich_front[i] = sp
        else:
            rich_body[i - first_chapter_idx] = sp

    # Section 0: Cover page (if enabled)
    if opts.generate_cover:
        if cov.custom_cover_path and Path(cov.custom_cover_path).is_file():
            try:
                tpl_doc = Document(str(cov.custom_cover_path))
                for child in list(tpl_doc.element.body):
                    if not child.tag.endswith("sectPr"):
                        doc.element.body.append(child)
            except Exception:
                _add_cover_page(doc, preset, cov, title_fallback=input_path.stem.replace("_", " "))
        else:
            _add_cover_page(doc, preset, cov, title_fallback=input_path.stem.replace("_", " "))
        next_sec = doc.add_section(WD_SECTION.NEW_PAGE)
        _clear_page_border(next_sec)
        _configure_section(next_sec, preset)
    else:
        _configure_section(doc.sections[0], preset)

    # Collect final captions for List of Tables / List of Figures
    table_captions: list[str] = []
    figure_captions: list[str] = []
    for k, c in classified:
        if k == "caption":
            mc = CAPTION_RE.match(str(c))
            if mc:
                if _caption_family(mc.group(1)) == "tbl":
                    table_captions.append(str(c))
                else:
                    figure_captions.append(str(c))

    # Helper to enter/exit Landscape section safely while keeping continuous page numbering
    def enter_landscape() -> None:
        land_sec = doc.add_section(WD_SECTION.NEW_PAGE)
        _clear_page_border(land_sec)
        _configure_section(land_sec, preset, landscape=True)
        if opts.add_page_numbers:
            _set_page_number_format(land_sec, fmt="decimal", start=None)
            _apply_page_number(land_sec, preset, suppress=False)
        else:
            _apply_page_number(land_sec, preset, suppress=True)
        result.landscape_pages_count += 1

    def restore_portrait() -> None:
        port_sec = doc.add_section(WD_SECTION.NEW_PAGE)
        _clear_page_border(port_sec)
        _configure_section(port_sec, preset, landscape=False)
        if opts.add_page_numbers:
            _set_page_number_format(port_sec, fmt="decimal", start=None)
            _apply_page_number(port_sec, preset, suppress=False)
        else:
            _apply_page_number(port_sec, preset, suppress=True)

    # Helper to render a single block
    def render_block(
        kind: BlockKind,
        content: object,
        first_chapter: bool = False,
        next_kind: BlockKind | None = None,
        rich_spans: list[InlineSpan] | None = None,
    ) -> None:
        if kind == "table":
            _style_table(doc, content, preset)  # type: ignore[arg-type]
            result.tables_count += 1
            return

        if kind == "image":
            img_payload = content  # type: ignore[assignment]
            use_landscape = _should_use_landscape(img_payload, preset)
            if use_landscape:
                enter_landscape()

            ok = _style_image(
                doc,
                img_payload,  # type: ignore[arg-type]
                preset,
                keep_with_next=(next_kind == "caption"),
                landscape=use_landscape,
                warnings_out=result.warnings,
            )
            if ok:
                result.images_count += 1
            return

        text = str(content)
        if kind == "chapter":
            if not first_chapter:
                doc.add_page_break()
            p = doc.add_paragraph(style="Heading 1")
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if preset.chapter_align == "center" else WD_ALIGN_PARAGRAPH.LEFT
            pf = p.paragraph_format
            pf.space_before = Pt(6)
            pf.space_after = Pt(12)
            pf.line_spacing = 1.25
            pf.first_line_indent = Cm(0)
            pf.keep_with_next = True
            display = text.upper() if preset.chapter_uppercase else text
            run = p.add_run(display)
            _set_run_font(run, preset.font_name, preset.chapter_size_pt, bold=True, color=(31, 58, 95))
            result.chapters_count += 1
            result.paragraphs_count += 1
            return

        if kind == "front_heading":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pf = p.paragraph_format
            pf.space_before = Pt(6)
            pf.space_after = Pt(12)
            pf.first_line_indent = Cm(0)
            pf.keep_with_next = True
            run = p.add_run(text.upper())
            _set_run_font(run, preset.font_name, preset.chapter_size_pt, bold=True, color=(31, 58, 95))
            result.headings_count += 1
            result.paragraphs_count += 1
            return

        if kind == "ref_heading":
            doc.add_page_break()
            p = doc.add_paragraph(style="Heading 1")
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pf = p.paragraph_format
            pf.space_before = Pt(6)
            pf.space_after = Pt(12)
            pf.first_line_indent = Cm(0)
            pf.keep_with_next = True
            run = p.add_run(text.upper())
            _set_run_font(run, preset.font_name, preset.chapter_size_pt, bold=True, color=(31, 58, 95))
            result.headings_count += 1
            result.paragraphs_count += 1
            return

        if kind in ("heading1", "heading2", "heading3"):
            style_map = {"heading1": "Heading 2", "heading2": "Heading 3", "heading3": "Heading 3"}
            size_map = {
                "heading1": preset.heading1_size_pt,
                "heading2": preset.heading2_size_pt,
                "heading3": preset.heading3_size_pt,
            }
            p = doc.add_paragraph(style=style_map[kind])
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            pf = p.paragraph_format
            pf.space_before = Pt(10 if kind == "heading1" else 6)
            pf.space_after = Pt(4)
            pf.line_spacing = preset.line_spacing
            pf.first_line_indent = Cm(0)
            pf.keep_with_next = True
            run = p.add_run(text)
            _set_run_font(
                run,
                preset.font_name,
                size_map[kind],
                bold=(kind in ("heading1", "heading2")),
                italic=(kind in ("heading2", "heading3")),
            )
            result.headings_count += 1
            result.paragraphs_count += 1
            return

        if kind == "caption":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pf = p.paragraph_format
            pf.space_before = Pt(4)
            pf.space_after = Pt(6)
            pf.first_line_indent = Cm(0)
            # Keep table caption attached to the table right underneath it
            if next_kind == "table":
                pf.keep_with_next = True
            run = p.add_run(text)
            _set_run_font(run, preset.font_name, max(11.0, preset.body_size_pt - 1), bold=False, italic=True)
            result.captions_count += 1
            result.paragraphs_count += 1
            return

        if kind == "ref_item":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            pf = p.paragraph_format
            pf.left_indent = Cm(0.8)
            pf.first_line_indent = Cm(-0.8)
            pf.space_before = Pt(0)
            pf.space_after = Pt(4)
            pf.line_spacing = 1.25
            run = p.add_run(text)
            _set_run_font(run, preset.font_name, preset.body_size_pt)
            result.references_count += 1
            result.paragraphs_count += 1
            return

        if kind == "bullet":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            pf = p.paragraph_format
            pf.left_indent = Cm(1.0)
            pf.first_line_indent = Cm(-0.5)
            pf.space_before = Pt(0)
            pf.space_after = Pt(preset.space_after_pt)
            pf.line_spacing = preset.line_spacing
            r_dash = p.add_run("–  ")
            _set_run_font(r_dash, preset.font_name, preset.body_size_pt)
            if rich_spans:
                # Strip leading bullet marker from first text span if present
                trimmed_spans = list(rich_spans)
                if trimmed_spans and trimmed_spans[0].kind == "text":
                    stripped = re.sub(r"^[-*•+]\s+", "", trimmed_spans[0].text, count=1)
                    trimmed_spans[0] = InlineSpan(
                        kind="text",
                        text=stripped,
                        bold=trimmed_spans[0].bold,
                        italic=trimmed_spans[0].italic,
                        underline=trimmed_spans[0].underline,
                        url=trimmed_spans[0].url,
                    )
                _render_rich_spans(p, trimmed_spans, preset.font_name, preset.body_size_pt)
            else:
                run = p.add_run(text)
                _set_run_font(run, preset.font_name, preset.body_size_pt)
            result.paragraphs_count += 1
            return

        # Standard body paragraph
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf = p.paragraph_format
        pf.space_before = Pt(preset.space_before_pt)
        pf.space_after = Pt(preset.space_after_pt)
        pf.line_spacing = preset.line_spacing
        pf.first_line_indent = Cm(preset.first_line_indent_cm)
        if rich_spans:
            _render_rich_spans(p, rich_spans, preset.font_name, preset.body_size_pt)
        else:
            run = p.add_run(text)
            _set_run_font(run, preset.font_name, preset.body_size_pt)
        result.paragraphs_count += 1

    # Front matter section (Roman numerals)
    has_ack = any(
        kind in ("chapter", "h1", "h2", "body")
        and re.match(r"^(LỜI CẢM ƠN|ACKNOWLEDGEMENTS?|ACKNOWLEDGMENTS?)\b", str(content).strip(), re.IGNORECASE)
        for kind, content in classified
        if isinstance(content, str)
    )
    has_front_section = bool(front_items) or opts.insert_toc or (not has_ack)
    if has_front_section:
        front_sec = doc.sections[-1]
        if opts.add_page_numbers:
            _set_page_number_format(front_sec, fmt="lowerRoman", start=1)
            _apply_page_number(front_sec, preset, suppress=False)
        else:
            _apply_page_number(front_sec, preset, suppress=True)

        if not has_ack:
            ack_title = "ACKNOWLEDGMENTS" if cov.report_lang == "en" else "LỜI CẢM ƠN"
            p_ack_h = doc.add_paragraph()
            p_ack_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_ack_h.paragraph_format.space_before = Pt(6)
            p_ack_h.paragraph_format.space_after = Pt(12)
            p_ack_h.paragraph_format.first_line_indent = Cm(0)
            r_ack_h = p_ack_h.add_run(ack_title)
            _set_run_font(r_ack_h, preset.font_name, preset.chapter_size_pt, bold=True, color=(0, 0, 0))

            advisor_txt = cov.advisor.strip() or ("the advisor" if cov.report_lang == "en" else "Quý Thầy/Cô hướng dẫn")
            school_txt = (preset.name_en if cov.report_lang == "en" else preset.name_vi) or "Nhà trường"
            if cov.report_lang == "en":
                ack_body = (
                    f"I would like to express my sincere gratitude to {advisor_txt} for the dedicated guidance, "
                    f"valuable feedback, and continuous encouragement throughout the completion of this report. "
                    f"I also thank the lecturers of {school_txt} for providing the foundational knowledge and "
                    f"favorable conditions during my study and research."
                )
            else:
                ack_body = (
                    f"Em xin chân thành cảm ơn {advisor_txt} đã tận tình hướng dẫn, đóng góp nhiều ý kiến quý báu "
                    f"và tạo điều kiện thuận lợi để em hoàn thành báo cáo này. Em cũng xin gửi lời cảm ơn đến "
                    f"Quý Thầy/Cô {school_txt} đã trang bị kiến thức nền tảng trong suốt quá trình học tập."
                )
            p_ack_b = doc.add_paragraph()
            p_ack_b.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p_ack_b.paragraph_format.line_spacing = preset.line_spacing
            p_ack_b.paragraph_format.space_after = Pt(preset.space_after_pt)
            p_ack_b.paragraph_format.first_line_indent = Cm(preset.first_line_indent_cm)
            r_ack_b = p_ack_b.add_run(ack_body)
            _set_run_font(r_ack_b, preset.font_name, preset.body_size_pt)
            doc.add_page_break()

        if opts.insert_toc:
            toc_entries, tbl_entries, fig_entries = _estimate_toc_entries(body_items, preset)
            _insert_toc_block(doc, preset, lang=cov.report_lang, toc_entries=toc_entries)
            lbls = COVER_LABELS[cov.report_lang if cov.report_lang in COVER_LABELS else "vi"]
            _insert_caption_list(doc, preset, lbls["lot_title"], tbl_entries)
            _insert_caption_list(doc, preset, lbls["lof_title"], fig_entries)
            if front_items:
                doc.add_page_break()

        for idx, (kind, content) in enumerate(front_items):
            nxt = front_items[idx + 1][0] if idx + 1 < len(front_items) else None
            render_block(kind, content, next_kind=nxt, rich_spans=rich_front.get(idx))

    # Body matter section (Arabic numerals starting at 1)
    if body_items:
        if has_front_section:
            body_sec = doc.add_section(WD_SECTION.NEW_PAGE)
            _clear_page_border(body_sec)
            _configure_section(body_sec, preset)
        else:
            body_sec = doc.sections[-1]

        if opts.add_page_numbers:
            _set_page_number_format(body_sec, fmt="decimal", start=1)
            _apply_page_number(body_sec, preset, suppress=False)
        else:
            _apply_page_number(body_sec, preset, suppress=True)

        first_ch_done = False
        idx = 0
        while idx < len(body_items):
            kind, content = body_items[idx]
            nxt = body_items[idx + 1][0] if idx + 1 < len(body_items) else None

            # Auto-rotate wide tables (>= 6 columns), keeping adjacent table caption on the same Landscape page
            if kind == "caption" and nxt == "table" and _should_table_use_landscape(body_items[idx + 1][1]):  # type: ignore[arg-type]
                enter_landscape()
                render_block(kind, content, next_kind="table")
                idx += 1
                render_block(body_items[idx][0], body_items[idx][1])
                idx += 1
                if idx < len(body_items):
                    restore_portrait()
                continue

            if kind == "table" and _should_table_use_landscape(content):  # type: ignore[arg-type]
                enter_landscape()
                render_block(kind, content)
                idx += 1
                if idx < len(body_items):
                    restore_portrait()
                continue

            if kind == "image" and _should_use_landscape(content, preset):  # type: ignore[arg-type]
                # Enter Landscape section, render image (+ its caption if present), then restore Portrait!
                render_block(kind, content, first_chapter=False, next_kind=nxt)
                idx += 1

                if idx < len(body_items) and body_items[idx][0] == "caption":
                    cap_kind, cap_content = body_items[idx]
                    render_block(cap_kind, cap_content)
                    idx += 1

                # Restore Portrait section for ALL following content (preserving continuous page numbers!)
                if idx < len(body_items):
                    restore_portrait()
                continue

            is_first_ch = kind == "chapter" and not first_ch_done
            if is_first_ch:
                first_ch_done = True
            render_block(
                kind,
                content,
                first_chapter=is_first_ch,
                next_kind=nxt,
                rich_spans=rich_body.get(idx),
            )
            idx += 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        doc.save(str(out_path))
    except PermissionError as exc:
        raise PermissionError(
            f"Không thể ghi tệp '{out_path.name}' vì tệp đang được mở trong Microsoft Word. Vui lòng đóng tệp rồi thử lại."
        ) from exc
    return result
