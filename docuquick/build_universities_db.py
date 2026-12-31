"""Generator script for docuquick/data/universities.json (164 Vietnamese institutions nationwide)."""

from __future__ import annotations

import json
from pathlib import Path

DEFAULT_RULE = {
    "margins_cm": {"left": 3.5, "right": 2.0, "top": 2.5, "bottom": 2.5},
    "font_name": "Times New Roman",
    "body_size_pt": 13.0,
    "chapter_size_pt": 16.0,
    "heading1_size_pt": 13.0,
    "heading2_size_pt": 13.0,
    "heading3_size_pt": 13.0,
    "line_spacing": 1.5,
    "space_before_pt": 0.0,
    "space_after_pt": 6.0,
    "first_line_indent_cm": 1.27,
    "alignment": "justify",
    "chapter_align": "center",
    "chapter_uppercase": True,
    "page_number_pos": "bottom_center",
    "source_type": "standard",
    "note_vi": "Áp dụng khung chuẩn học thuật phổ biến tại Việt Nam (A4, Times New Roman 13pt, lề 3.5/2.0/2.5/2.5 cm).",
    "note_en": "Uses the standard Vietnamese academic template (A4, Times New Roman 13pt, margins 3.5/2.0/2.5/2.5 cm).",
}

# Tuple: (code, name_vi, name_en, region, city, ministry_label, overrides_dict)
SCHOOLS: list[tuple[str, str, str, str, str, str, dict]] = [
    # --- NATIONAL & MAJOR VERIFIED PRESETS ---
    ("HUST", "Đại học Bách khoa Hà Nội", "Hanoi University of Science and Technology", "north", "Hà Nội", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {
        "margins_cm": {"left": 3.0, "right": 2.0, "top": 2.5, "bottom": 2.5},
        "line_spacing": 1.3, "space_after_pt": 4.0, "page_number_pos": "bottom_right",
        "source_type": "verified",
        "note_vi": "Chuẩn đồ án/khóa luận HUST: Lề 3.0/2.0/2.5/2.5 cm, Times New Roman 13pt, giãn dòng 1.3.",
        "note_en": "HUST thesis guideline: margins 3.0/2.0/2.5/2.5 cm, Times New Roman 13pt, 1.3 line spacing.",
    }),
    ("HCMUT", "Trường Đại học Bách khoa - ĐHQG TP.HCM", "Ho Chi Minh City University of Technology", "south", "TP.HCM", "ĐẠI HỌC QUỐC GIA TP. HỒ CHÍ MINH", {
        "margins_cm": {"left": 3.5, "right": 2.0, "top": 3.0, "bottom": 3.5},
        "line_spacing": 1.5, "space_after_pt": 6.0, "page_number_pos": "bottom_center",
        "source_type": "verified",
        "note_vi": "Chuẩn HCMUT: Lề Trái 3.5, Phải 2.0, Trên 3.0, Dưới 3.5 cm; Times New Roman 13pt; giãn dòng 1.5.",
        "note_en": "HCMUT guideline: margins L3.5/R2.0/T3.0/B3.5 cm, Times New Roman 13pt, 1.5 line spacing.",
    }),
    ("NEU", "Đại học Kinh tế Quốc dân", "National Economics University", "north", "Hà Nội", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {
        "margins_cm": {"left": 3.5, "right": 2.5, "top": 2.5, "bottom": 2.5},
        "line_spacing": 1.3, "space_after_pt": 4.0, "page_number_pos": "bottom_center",
        "source_type": "verified",
        "note_vi": "Chuẩn NEU: Lề 3.5/2.5/2.5/2.5 cm, Times New Roman 13pt, giãn dòng 1.3.",
        "note_en": "NEU guideline: margins 3.5/2.5/2.5/2.5 cm, Times New Roman 13pt, 1.3 line spacing.",
    }),
    ("UEH", "Đại học Kinh tế TP. Hồ Chí Minh", "University of Economics Ho Chi Minh City", "south", "TP.HCM", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {
        "margins_cm": {"left": 3.5, "right": 2.0, "top": 2.5, "bottom": 2.5},
        "line_spacing": 1.2, "space_after_pt": 6.0, "page_number_pos": "bottom_center",
        "source_type": "verified",
        "note_vi": "Chuẩn UEH: Lề 3.5/2.0/2.5/2.5 cm, Times New Roman 13pt, giãn dòng 1.2.",
        "note_en": "UEH guideline: margins 3.5/2.0/2.5/2.5 cm, Times New Roman 13pt, 1.2 line spacing.",
    }),
    ("FTU", "Trường Đại học Ngoại thương", "Foreign Trade University", "north", "Hà Nội", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {
        "margins_cm": {"left": 3.5, "right": 2.0, "top": 2.5, "bottom": 2.4},
        "line_spacing": 1.5, "space_after_pt": 0.0, "page_number_pos": "bottom_center",
        "source_type": "verified",
        "note_vi": "Chuẩn FTU: Lề Trái 3.5, Phải 2.0, Trên 2.5, Dưới 2.4 cm; giãn dòng 1.5; không giãn đoạn thừa.",
        "note_en": "FTU guideline: margins L3.5/R2.0/T2.5/B2.4 cm, 1.5 line spacing, 0pt paragraph spacing.",
    }),
    ("UET", "Trường Đại học Công nghệ - ĐHQGHN", "VNU University of Engineering and Technology", "north", "Hà Nội", "ĐẠI HỌC QUỐC GIA HÀ NỘI", {
        "margins_cm": {"left": 3.5, "right": 2.0, "top": 2.5, "bottom": 2.5},
        "line_spacing": 1.3, "page_number_pos": "bottom_center",
        "source_type": "verified",
        "note_vi": "Chuẩn ĐH Công nghệ - ĐHQGHN: Lề 3.5/2.0/2.5/2.5 cm, Times New Roman 13pt, giãn dòng 1.3.",
        "note_en": "VNU-UET guideline: margins 3.5/2.0/2.5/2.5 cm, Times New Roman 13pt, 1.3 line spacing.",
    }),
    ("PTIT", "Học viện Công nghệ Bưu chính Viễn thông", "Posts and Telecommunications Institute of Technology", "north", "Hà Nội", "BỘ THÔNG TIN VÀ TRUYỀN THÔNG", {
        "margins_cm": {"left": 3.5, "right": 2.0, "top": 2.5, "bottom": 2.5},
        "line_spacing": 1.3, "page_number_pos": "bottom_center",
        "source_type": "verified",
        "note_vi": "Chuẩn PTIT: Lề 3.5/2.0/2.5/2.5 cm, Times New Roman 13pt, giãn dòng 1.3.",
        "note_en": "PTIT guideline: margins 3.5/2.0/2.5/2.5 cm, Times New Roman 13pt, 1.3 line spacing.",
    }),
    ("FPT", "Trường Đại học FPT", "FPT University", "national", "Toàn quốc", "TRƯỜNG ĐẠI HỌC FPT", {
        "margins_cm": {"left": 3.0, "right": 2.0, "top": 2.5, "bottom": 2.5},
        "body_size_pt": 12.0, "line_spacing": 1.3, "page_number_pos": "bottom_right",
        "source_type": "verified",
        "note_vi": "Chuẩn FPT: Lề 3.0/2.0/2.5/2.5 cm, cỡ chữ 12pt, giãn dòng 1.3, đánh số góc phải dưới.",
        "note_en": "FPT University guideline: margins 3.0/2.0/2.5/2.5 cm, 12pt body, 1.3 spacing, bottom-right page numbers.",
    }),
    ("VNU-HUS", "Trường Đại học Khoa học Tự nhiên - ĐHQGHN", "VNU University of Science", "north", "Hà Nội", "ĐẠI HỌC QUỐC GIA HÀ NỘI", {"line_spacing": 1.3, "source_type": "verified", "note_vi": "Chuẩn khối ĐHQGHN: Lề 3.5/2.0/2.5/2.5 cm, giãn dòng 1.3.", "note_en": "VNU Hanoi standard: margins 3.5/2.0/2.5/2.5 cm, 1.3 spacing."}),
    ("VNU-USSH", "Trường Đại học Khoa học Xã hội và Nhân văn - ĐHQGHN", "VNU University of Social Sciences and Humanities", "north", "Hà Nội", "ĐẠI HỌC QUỐC GIA HÀ NỘI", {"line_spacing": 1.5}),
    ("VNU-UEB", "Trường Đại học Kinh tế - ĐHQGHN", "VNU University of Economics and Business", "north", "Hà Nội", "ĐẠI HỌC QUỐC GIA HÀ NỘI", {"line_spacing": 1.3}),
    ("VNU-ULIS", "Trường Đại học Ngoại ngữ - ĐHQGHN", "VNU University of Languages and International Studies", "north", "Hà Nội", "ĐẠI HỌC QUỐC GIA HÀ NỘI", {"line_spacing": 1.5}),
    ("VNU-UEd", "Trường Đại học Giáo dục - ĐHQGHN", "VNU University of Education", "north", "Hà Nội", "ĐẠI HỌC QUỐC GIA HÀ NỘI", {"line_spacing": 1.5}),
    ("VNU-UMP", "Trường Đại học Y Dược - ĐHQGHN", "VNU University of Medicine and Pharmacy", "north", "Hà Nội", "ĐẠI HỌC QUỐC GIA HÀ NỘI", {"line_spacing": 1.5}),
    ("VNU-UL", "Trường Đại học Luật - ĐHQGHN", "VNU School of Law", "north", "Hà Nội", "ĐẠI HỌC QUỐC GIA HÀ NỘI", {"line_spacing": 1.5}),
    ("VNU-IS", "Trường Quốc tế - ĐHQGHN", "VNU International School", "north", "Hà Nội", "ĐẠI HỌC QUỐC GIA HÀ NỘI", {"body_size_pt": 12.0, "line_spacing": 1.5}),
    ("VNU-VJU", "Trường Đại học Việt Nhật - ĐHQGHN", "Vietnam Japan University", "north", "Hà Nội", "ĐẠI HỌC QUỐC GIA HÀ NỘI", {"body_size_pt": 12.0, "line_spacing": 1.3}),

    # --- NORTH ---
    ("AOF", "Học viện Tài chính", "Academy of Finance", "north", "Hà Nội", "BỘ TÀI CHÍNH", {"line_spacing": 1.3}),
    ("BA", "Học viện Ngân hàng", "Banking Academy", "north", "Hà Nội", "NGÂN HÀNG NHÀ NƯỚC VIỆT NAM", {"line_spacing": 1.3}),
    ("DAV", "Học viện Ngoại giao", "Diplomatic Academy of Vietnam", "north", "Hà Nội", "BỘ NGOẠI GIAO", {"line_spacing": 1.5}),
    ("AJC", "Học viện Báo chí và Tuyên truyền", "Academy of Journalism and Communication", "north", "Hà Nội", "HỌC VIỆN CHÍNH TRỊ QUỐC GIA HỒ CHÍ MINH", {"line_spacing": 1.5}),
    ("VNUA", "Học viện Nông nghiệp Việt Nam", "Vietnam National University of Agriculture", "north", "Hà Nội", "BỘ NÔNG NGHIỆP VÀ PTNT", {"line_spacing": 1.5}),
    ("VUTM", "Học viện Y - Dược học cổ truyền Việt Nam", "Vietnam University of Traditional Medicine", "north", "Hà Nội", "BỘ Y TẾ", {"line_spacing": 1.5}),
    ("KMA", "Học viện Kỹ thuật Mật mã", "Academy of Cryptography Techniques", "north", "Hà Nội", "BAN CƠ YẾU CHÍNH PHỦ", {"line_spacing": 1.3}),
    ("MTA", "Học viện Kỹ thuật Quân sự", "Le Quy Don Technical University", "north", "Hà Nội", "BỘ QUỐC PHÒNG", {"line_spacing": 1.3}),
    ("VMMU", "Học viện Quân y", "Vietnam Military Medical University", "north", "Hà Nội", "BỘ QUỐC PHÒNG", {"line_spacing": 1.5}),
    ("HMU", "Trường Đại học Y Hà Nội", "Hanoi Medical University", "north", "Hà Nội", "BỘ Y TẾ", {"line_spacing": 1.5}),
    ("HUP", "Trường Đại học Dược Hà Nội", "Hanoi University of Pharmacy", "north", "Hà Nội", "BỘ Y TẾ", {"line_spacing": 1.5}),
    ("HNUE", "Trường Đại học Sư phạm Hà Nội", "Hanoi National University of Education", "north", "Hà Nội", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.5}),
    ("HUCE", "Trường Đại học Xây dựng Hà Nội", "Hanoi University of Civil Engineering", "north", "Hà Nội", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.3}),
    ("HAU", "Trường Đại học Kiến trúc Hà Nội", "Hanoi Architectural University", "north", "Hà Nội", "BỘ XÂY DỰNG", {"line_spacing": 1.3}),
    ("UTC", "Trường Đại học Giao thông Vận tải", "University of Transport and Communications", "north", "Hà Nội", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.3}),
    ("HaUI", "Trường Đại học Công nghiệp Hà Nội", "Hanoi University of Industry", "north", "Hà Nội", "BỘ CÔNG THƯƠNG", {"line_spacing": 1.3}),
    ("TMU", "Trường Đại học Thương mại", "Thuongmai University", "north", "Hà Nội", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.3}),
    ("HLU", "Trường Đại học Luật Hà Nội", "Hanoi Law University", "north", "Hà Nội", "BỘ TƯ PHÁP", {"line_spacing": 1.5}),
    ("HUMG", "Trường Đại học Mỏ - Địa chất", "Hanoi University of Mining and Geology", "north", "Hà Nội", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.3}),
    ("TLU", "Trường Đại học Thủy lợi", "Thuyloi University", "north", "Hà Nội", "BỘ NÔNG NGHIỆP VÀ PTNT", {"line_spacing": 1.3}),
    ("VNUF", "Trường Đại học Lâm nghiệp", "Vietnam National University of Forestry", "north", "Hà Nội", "BỘ NÔNG NGHIỆP VÀ PTNT", {"line_spacing": 1.5}),
    ("EPU", "Trường Đại học Điện lực", "Electric Power University", "north", "Hà Nội", "BỘ CÔNG THƯƠNG", {"line_spacing": 1.3}),
    ("UTT", "Trường Đại học Công nghệ Giao thông Vận tải", "University of Transport Technology", "north", "Hà Nội", "BỘ GIAO THÔNG VẬN TẢI", {"line_spacing": 1.3}),
    ("HOU", "Trường Đại học Mở Hà Nội", "Hanoi Open University", "north", "Hà Nội", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.5}),
    ("HNMU", "Trường Đại học Thủ đô Hà Nội", "Hanoi Metropolitan University", "north", "Hà Nội", "UBND TP. HÀ NỘI", {"line_spacing": 1.5}),
    ("HANU", "Trường Đại học Hà Nội", "Hanoi University", "north", "Hà Nội", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.5}),
    ("HUNRE", "Trường Đại học Tài nguyên và Môi trường Hà Nội", "Hanoi University of Natural Resources and Environment", "north", "Hà Nội", "BỘ TÀI NGUYÊN VÀ MÔI TRƯỜNG", {"line_spacing": 1.5}),
    ("HUC", "Trường Đại học Văn hóa Hà Nội", "Hanoi University of Culture", "north", "Hà Nội", "BỘ VĂN HÓA, THỂ THAO VÀ DU LỊCH", {"line_spacing": 1.5}),
    ("PHENIKAA", "Trường Đại học Phenikaa", "Phenikaa University", "north", "Hà Nội", "TRƯỜNG ĐẠI HỌC PHENIKAA", {"line_spacing": 1.3}),
    ("VINUNI", "Trường Đại học VinUni", "VinUniversity", "north", "Hà Nội", "VINUNIVERSITY", {"body_size_pt": 12.0, "line_spacing": 1.3}),
    ("CMC", "Trường Đại học CMC", "CMC University", "north", "Hà Nội", "TRƯỜNG ĐẠI HỌC CMC", {"body_size_pt": 12.0, "line_spacing": 1.3}),
    ("TLU-HN", "Trường Đại học Thăng Long", "Thang Long University", "north", "Hà Nội", "TRƯỜNG ĐẠI HỌC THĂNG LONG", {"line_spacing": 1.3}),
    ("DNU", "Trường Đại học Đại Nam", "Dai Nam University", "north", "Hà Nội", "TRƯỜNG ĐẠI HỌC ĐẠI NAM", {"line_spacing": 1.5}),
    ("NAPA", "Học viện Hành chính Quốc gia", "National Academy of Public Administration", "north", "Hà Nội", "BỘ NỘI VỤ", {"line_spacing": 1.5}),
    ("APD", "Học viện Chính sách và Phát triển", "Academy of Policy and Development", "north", "Hà Nội", "BỘ KẾ HOẠCH VÀ ĐẦU TƯ", {"line_spacing": 1.3}),
    ("USTH", "Trường Đại học Khoa học và Công nghệ Hà Nội", "University of Science and Technology of Hanoi", "north", "Hà Nội", "VIỆN HÀN LÂM KH&CN VIỆT NAM", {"body_size_pt": 12.0, "line_spacing": 1.3}),
    ("HPU2", "Trường Đại học Sư phạm Hà Nội 2", "Hanoi Pedagogical University 2", "north", "Vĩnh Phúc", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.5}),
    ("TNUT", "Trường Đại học Kỹ thuật Công nghiệp - ĐH Thái Nguyên", "Thai Nguyen University of Technology", "north", "Thái Nguyên", "ĐẠI HỌC THÁI NGUYÊN", {"line_spacing": 1.3}),
    ("ICTU", "Trường Đại học Công nghệ Thông tin và Truyền thông - ĐH Thái Nguyên", "Thai Nguyen University of ICT", "north", "Thái Nguyên", "ĐẠI HỌC THÁI NGUYÊN", {"line_spacing": 1.3}),
    ("TUEBA", "Trường Đại học Kinh tế và Quản trị Kinh doanh - ĐH Thái Nguyên", "TNU University of Economics and Business Administration", "north", "Thái Nguyên", "ĐẠI HỌC THÁI NGUYÊN", {"line_spacing": 1.3}),
    ("TUAF", "Trường Đại học Nông Lâm - ĐH Thái Nguyên", "TNU University of Agriculture and Forestry", "north", "Thái Nguyên", "ĐẠI HỌC THÁI NGUYÊN", {"line_spacing": 1.5}),
    ("TUMP", "Trường Đại học Y - Dược - ĐH Thái Nguyên", "TNU University of Medicine and Pharmacy", "north", "Thái Nguyên", "ĐẠI HỌC THÁI NGUYÊN", {"line_spacing": 1.5}),
    ("TNUS", "Trường Đại học Khoa học - ĐH Thái Nguyên", "TNU University of Sciences", "north", "Thái Nguyên", "ĐẠI HỌC THÁI NGUYÊN", {"line_spacing": 1.5}),
    ("TNUE", "Trường Đại học Sư phạm - ĐH Thái Nguyên", "TNU University of Education", "north", "Thái Nguyên", "ĐẠI HỌC THÁI NGUYÊN", {"line_spacing": 1.5}),
    ("VMU", "Trường Đại học Hàng hải Việt Nam", "Vietnam Maritime University", "north", "Hải Phòng", "BỘ GIAO THÔNG VẬN TẢI", {"line_spacing": 1.3}),
    ("HPMU", "Trường Đại học Y Dược Hải Phòng", "Haiphong University of Medicine and Pharmacy", "north", "Hải Phòng", "BỘ Y TẾ", {"line_spacing": 1.5}),
    ("HPU", "Trường Đại học Hải Phòng", "Haiphong University", "north", "Hải Phòng", "UBND TP. HẢI PHÒNG", {"line_spacing": 1.5}),
    ("NDUN", "Trường Đại học Điều dưỡng Nam Định", "Nam Dinh University of Nursing", "north", "Nam Định", "BỘ Y TẾ", {"line_spacing": 1.5}),
    ("UNETI", "Trường Đại học Kinh tế - Kỹ thuật Công nghiệp", "University of Economics - Technology for Industries", "north", "Hà Nội / Nam Định", "BỘ CÔNG THƯƠNG", {"line_spacing": 1.3}),
    ("UTEHY", "Trường Đại học Sư phạm Kỹ thuật Hưng Yên", "Hung Yen University of Technology and Education", "north", "Hưng Yên", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.3}),
    ("SDU", "Trường Đại học Sao Đỏ", "Sao Do University", "north", "Hải Dương", "BỘ CÔNG THƯƠNG", {"line_spacing": 1.3}),
    ("HDTUM", "Trường Đại học Kỹ thuật Y tế Hải Dương", "Hai Duong Medical Technical University", "north", "Hải Dương", "BỘ Y TẾ", {"line_spacing": 1.5}),
    ("HDU", "Trường Đại học Hồng Đức", "Hong Duc University", "north", "Thanh Hóa", "UBND TỈNH THANH HÓA", {"line_spacing": 1.5}),
    ("VINHUNI", "Trường Đại học Vinh", "Vinh University", "central", "Nghệ An", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.5}),
    ("TBU", "Trường Đại học Tây Bắc", "Tay Bac University", "north", "Sơn La", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.5}),
    ("TQU", "Trường Đại học Tân Trào", "Tan Trao University", "north", "Tuyên Quang", "UBND TỈNH TUYÊN QUANG", {"line_spacing": 1.5}),
    ("HaLongU", "Trường Đại học Hạ Long", "Ha Long University", "north", "Quảng Ninh", "UBND TỈNH QUẢNG NINH", {"line_spacing": 1.5}),
    ("HVU", "Trường Đại học Hùng Vương", "Hung Vuong University", "north", "Phú Thọ", "UBND TỈNH PHÚ THỌ", {"line_spacing": 1.5}),

    # --- CENTRAL & HIGHLANDS ---
    ("DUT", "Trường Đại học Bách khoa - ĐH Đà Nẵng", "Da Nang University of Science and Technology", "central", "Đà Nẵng", "ĐẠI HỌC ĐÀ NẴNG", {
        "margins_cm": {"left": 3.5, "right": 2.0, "top": 2.5, "bottom": 2.5}, "line_spacing": 1.3,
        "source_type": "verified",
        "note_vi": "Chuẩn ĐH Bách khoa Đà Nẵng: Lề 3.5/2.0/2.5/2.5 cm, Times New Roman 13pt, giãn dòng 1.3.",
        "note_en": "DUT (Da Nang) guideline: margins 3.5/2.0/2.5/2.5 cm, Times New Roman 13pt, 1.3 spacing.",
    }),
    ("DUE", "Trường Đại học Kinh tế - ĐH Đà Nẵng", "University of Economics - The University of Danang", "central", "Đà Nẵng", "ĐẠI HỌC ĐÀ NẴNG", {"line_spacing": 1.3}),
    ("VKU", "Trường Đại học Công nghệ Thông tin và Truyền thông Việt - Hàn", "Vietnam - Korea University of ICT", "central", "Đà Nẵng", "ĐẠI HỌC ĐÀ NẴNG", {"line_spacing": 1.3}),
    ("UED", "Trường Đại học Sư phạm - ĐH Đà Nẵng", "University of Science and Education - UD", "central", "Đà Nẵng", "ĐẠI HỌC ĐÀ NẴNG", {"line_spacing": 1.5}),
    ("UFL", "Trường Đại học Ngoại ngữ - ĐH Đà Nẵng", "University of Foreign Language Studies - UD", "central", "Đà Nẵng", "ĐẠI HỌC ĐÀ NẴNG", {"line_spacing": 1.5}),
    ("UTE-DN", "Trường Đại học Sư phạm Kỹ thuật - ĐH Đà Nẵng", "University of Technology and Education - UD", "central", "Đà Nẵng", "ĐẠI HỌC ĐÀ NẴNG", {"line_spacing": 1.3}),
    ("DTU", "Đại học Duy Tân", "Duy Tan University", "central", "Đà Nẵng", "ĐẠI HỌC DUY TÂN", {"line_spacing": 1.3}),
    ("DAU", "Trường Đại học Kiến trúc Đà Nẵng", "Da Nang Architecture University", "central", "Đà Nẵng", "TRƯỜNG ĐẠI HỌC KIẾN TRÚC ĐÀ NẴNG", {"line_spacing": 1.3}),
    ("UDA", "Trường Đại học Đông Á", "Dong A University", "central", "Đà Nẵng", "TRƯỜNG ĐẠI HỌC ĐÔNG Á", {"line_spacing": 1.5}),
    ("HUS-HUE", "Trường Đại học Khoa học - ĐH Huế", "Hue University of Sciences", "central", "Huế", "ĐẠI HỌC HUẾ", {"line_spacing": 1.5}),
    ("HUMP", "Trường Đại học Y - Dược - ĐH Huế", "Hue University of Medicine and Pharmacy", "central", "Huế", "ĐẠI HỌC HUẾ", {"line_spacing": 1.5}),
    ("HUE-ED", "Trường Đại học Sư phạm - ĐH Huế", "Hue University of Education", "central", "Huế", "ĐẠI HỌC HUẾ", {"line_spacing": 1.5}),
    ("HUE-ECO", "Trường Đại học Kinh tế - ĐH Huế", "Hue University of Economics", "central", "Huế", "ĐẠI HỌC HUẾ", {"line_spacing": 1.3}),
    ("HUAF", "Trường Đại học Nông Lâm - ĐH Huế", "Hue University of Agriculture and Forestry", "central", "Huế", "ĐẠI HỌC HUẾ", {"line_spacing": 1.5}),
    ("HUL", "Trường Đại học Luật - ĐH Huế", "Hue University of Law", "central", "Huế", "ĐẠI HỌC HUẾ", {"line_spacing": 1.5}),
    ("HUFLIS", "Trường Đại học Ngoại ngữ - ĐH Huế", "Hue University of Foreign Languages", "central", "Huế", "ĐẠI HỌC HUẾ", {"line_spacing": 1.5}),
    ("NTU", "Trường Đại học Nha Trang", "Nha Trang University", "central", "Khánh Hòa", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.3}),
    ("QNU", "Trường Đại học Quy Nhơn", "Quy Nhon University", "central", "Bình Định", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.5}),
    ("PDU", "Trường Đại học Phạm Văn Đồng", "Pham Van Dong University", "central", "Quảng Ngãi", "UBND TỈNH QUẢNG NGÃI", {"line_spacing": 1.5}),
    ("QNAM", "Trường Đại học Quảng Nam", "Quang Nam University", "central", "Quảng Nam", "UBND TỈNH QUẢNG NAM", {"line_spacing": 1.5}),
    ("HTU", "Trường Đại học Hà Tĩnh", "Ha Tinh University", "central", "Hà Tĩnh", "UBND TỈNH HÀ TĨNH", {"line_spacing": 1.5}),
    ("PYU", "Trường Đại học Phú Yên", "Phu Yen University", "central", "Phú Yên", "UBND TỈNH PHÚ YÊN", {"line_spacing": 1.5}),
    ("TTN", "Trường Đại học Tây Nguyên", "Tay Nguyen University", "central", "Đắk Lắk", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.5}),
    ("BMU", "Trường Đại học Y Dược Buôn Ma Thuột", "Buon Ma Thuot Medical University", "central", "Đắk Lắk", "TRƯỜNG ĐH Y DƯỢC BUÔN MA THUỘT", {"line_spacing": 1.5}),
    ("DLU", "Trường Đại học Đà Lạt", "Dalat University", "central", "Lâm Đồng", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.5}),

    # --- SOUTH ---
    ("HCMUS", "Trường Đại học Khoa học Tự nhiên - ĐHQG TP.HCM", "VNU-HCM University of Science", "south", "TP.HCM", "ĐẠI HỌC QUỐC GIA TP. HỒ CHÍ MINH", {"line_spacing": 1.3}),
    ("UIT", "Trường Đại học Công nghệ Thông tin - ĐHQG TP.HCM", "VNU-HCM University of Information Technology", "south", "TP.HCM", "ĐẠI HỌC QUỐC GIA TP. HỒ CHÍ MINH", {
        "margins_cm": {"left": 3.5, "right": 2.0, "top": 2.5, "bottom": 2.5}, "line_spacing": 1.3,
        "source_type": "verified",
        "note_vi": "Chuẩn UIT (ĐHQG TP.HCM): Lề 3.5/2.0/2.5/2.5 cm, Times New Roman 13pt, giãn dòng 1.3.",
        "note_en": "UIT (VNU-HCM) guideline: margins 3.5/2.0/2.5/2.5 cm, Times New Roman 13pt, 1.3 spacing.",
    }),
    ("UEL", "Trường Đại học Kinh tế - Luật - ĐHQG TP.HCM", "VNU-HCM University of Economics and Law", "south", "TP.HCM", "ĐẠI HỌC QUỐC GIA TP. HỒ CHÍ MINH", {"line_spacing": 1.3}),
    ("HCMUSSH", "Trường Đại học Khoa học Xã hội và Nhân văn - ĐHQG TP.HCM", "VNU-HCM USSH", "south", "TP.HCM", "ĐẠI HỌC QUỐC GIA TP. HỒ CHÍ MINH", {"line_spacing": 1.5}),
    ("HCMIU", "Trường Đại học Quốc tế - ĐHQG TP.HCM", "VNU-HCM International University", "south", "TP.HCM", "ĐẠI HỌC QUỐC GIA TP. HỒ CHÍ MINH", {"body_size_pt": 12.0, "line_spacing": 1.5}),
    ("AGU", "Trường Đại học An Giang - ĐHQG TP.HCM", "An Giang University - VNU-HCM", "south", "An Giang", "ĐẠI HỌC QUỐC GIA TP. HỒ CHÍ MINH", {"line_spacing": 1.5}),
    ("HCMUTE", "Trường Đại học Sư phạm Kỹ thuật TP.HCM", "HCM City University of Technology and Education", "south", "TP.HCM", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.3}),
    ("HCMUE", "Trường Đại học Sư phạm TP.HCM", "HCM City University of Education", "south", "TP.HCM", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.5}),
    ("TDTU", "Trường Đại học Tôn Đức Thắng", "Ton Duc Thang University", "south", "TP.HCM", "TỔNG LIÊN ĐOÀN LAO ĐỘNG VIỆT NAM", {"line_spacing": 1.3}),
    ("IUH", "Trường Đại học Công nghiệp TP.HCM", "Industrial University of Ho Chi Minh City", "south", "TP.HCM", "BỘ CÔNG THƯƠNG", {"line_spacing": 1.3}),
    ("HUIT", "Trường Đại học Công Thương TP.HCM", "HCM City University of Industry and Trade", "south", "TP.HCM", "BỘ CÔNG THƯƠNG", {"line_spacing": 1.3}),
    ("NLU", "Trường Đại học Nông Lâm TP.HCM", "Nong Lam University", "south", "TP.HCM", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.5}),
    ("HUB", "Trường Đại học Ngân hàng TP.HCM", "Ho Chi Minh University of Banking", "south", "TP.HCM", "NGÂN HÀNG NHÀ NƯỚC VIỆT NAM", {"line_spacing": 1.3}),
    ("UFM", "Trường Đại học Tài chính - Marketing", "University of Finance - Marketing", "south", "TP.HCM", "BỘ TÀI CHÍNH", {"line_spacing": 1.3}),
    ("ULAW", "Trường Đại học Luật TP.HCM", "Ho Chi Minh City University of Law", "south", "TP.HCM", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.5}),
    ("UMP", "Đại học Y Dược TP.HCM", "University of Medicine and Pharmacy at HCMC", "south", "TP.HCM", "BỘ Y TẾ", {"line_spacing": 1.5}),
    ("PNTU", "Trường Đại học Y khoa Phạm Ngọc Thạch", "Pham Ngoc Thach University of Medicine", "south", "TP.HCM", "UBND TP. HỒ CHÍ MINH", {"line_spacing": 1.5}),
    ("UAH", "Trường Đại học Kiến trúc TP.HCM", "University of Architecture HCMC", "south", "TP.HCM", "BỘ XÂY DỰNG", {"line_spacing": 1.3}),
    ("UTH", "Trường Đại học Giao thông Vận tải TP.HCM", "University of Transport HCMC", "south", "TP.HCM", "BỘ GIAO THÔNG VẬN TẢI", {"line_spacing": 1.3}),
    ("HCMOU", "Trường Đại học Mở TP.HCM", "Ho Chi Minh City Open University", "south", "TP.HCM", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.5}),
    ("SGU", "Trường Đại học Sài Gòn", "Saigon University", "south", "TP.HCM", "UBND TP. HỒ CHÍ MINH", {"line_spacing": 1.5}),
    ("HUTECH", "Trường Đại học Công nghệ TP.HCM", "Ho Chi Minh City University of Technology (HUTECH)", "south", "TP.HCM", "TRƯỜNG ĐẠI HỌC CÔNG NGHỆ TP.HCM", {"line_spacing": 1.3}),
    ("VLU", "Trường Đại học Văn Lang", "Van Lang University", "south", "TP.HCM", "TRƯỜNG ĐẠI HỌC VĂN LANG", {"line_spacing": 1.3}),
    ("UEF", "Trường Đại học Kinh tế - Tài chính TP.HCM", "University of Economics and Finance", "south", "TP.HCM", "TRƯỜNG ĐH KINH TẾ - TÀI CHÍNH TP.HCM", {"line_spacing": 1.3}),
    ("HSU", "Trường Đại học Hoa Sen", "Hoa Sen University", "south", "TP.HCM", "TRƯỜNG ĐẠI HỌC HOA SEN", {"body_size_pt": 12.0, "line_spacing": 1.5}),
    ("NTTU", "Trường Đại học Nguyễn Tất Thành", "Nguyen Tat Thanh University", "south", "TP.HCM", "TRƯỜNG ĐH NGUYỄN TẤT THÀNH", {"line_spacing": 1.3}),
    ("HUFLIT", "Trường Đại học Ngoại ngữ - Tin học TP.HCM", "HUFLIT", "south", "TP.HCM", "TRƯỜNG ĐH NGOẠI NGỮ - TIN HỌC TP.HCM", {"line_spacing": 1.3}),
    ("UIS", "Trường Đại học Quốc tế Sài Gòn", "The Saigon International University", "south", "TP.HCM", "TRƯỜNG ĐH QUỐC TẾ SÀI GÒN", {"body_size_pt": 12.0, "line_spacing": 1.5}),
    ("HIU", "Trường Đại học Quốc tế Hồng Bàng", "Hong Bang International University", "south", "TP.HCM", "TRƯỜNG ĐH QUỐC TẾ HỒNG BÀNG", {"line_spacing": 1.3}),
    ("GDU", "Trường Đại học Gia Định", "Gia Dinh University", "south", "TP.HCM", "TRƯỜNG ĐẠI HỌC GIA ĐỊNH", {"line_spacing": 1.3}),
    ("CTU", "Trường Đại học Cần Thơ", "Can Tho University", "south", "Cần Thơ", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {
        "margins_cm": {"left": 3.5, "right": 2.0, "top": 2.5, "bottom": 2.5}, "line_spacing": 1.5,
        "source_type": "verified",
        "note_vi": "Chuẩn ĐH Cần Thơ: Lề 3.5/2.0/2.5/2.5 cm, Times New Roman 13pt, giãn dòng 1.5.",
        "note_en": "CTU guideline: margins 3.5/2.0/2.5/2.5 cm, Times New Roman 13pt, 1.5 spacing.",
    }),
    ("CTUMP", "Trường Đại học Y Dược Cần Thơ", "Can Tho University of Medicine and Pharmacy", "south", "Cần Thơ", "BỘ Y TẾ", {"line_spacing": 1.5}),
    ("CTUT", "Trường Đại học Kỹ thuật - Công nghệ Cần Thơ", "Can Tho University of Technology", "south", "Cần Thơ", "UBND TP. CẦN THƠ", {"line_spacing": 1.3}),
    ("TDU", "Trường Đại học Tây Đô", "Tay Do University", "south", "Cần Thơ", "TRƯỜNG ĐẠI HỌC TÂY ĐÔ", {"line_spacing": 1.5}),
    ("DNC", "Trường Đại học Nam Cần Thơ", "Nam Can Tho University", "south", "Cần Thơ", "TRƯỜNG ĐẠI HỌC NAM CẦN THƠ", {"line_spacing": 1.5}),
    ("TVU", "Trường Đại học Trà Vinh", "Tra Vinh University", "south", "Trà Vinh", "UBND TỈNH TRÀ VINH", {"line_spacing": 1.5}),
    ("MKU", "Trường Đại học Cửu Long", "Cuu Long University", "south", "Vĩnh Long", "TRƯỜNG ĐẠI HỌC CỬU LONG", {"line_spacing": 1.5}),
    ("VLUTE", "Trường Đại học Sư phạm Kỹ thuật Vĩnh Long", "Vinh Long University of Technology Education", "south", "Vĩnh Long", "BỘ LAO ĐỘNG - TB&XH", {"line_spacing": 1.3}),
    ("DThU", "Trường Đại học Đồng Tháp", "Dong Thap University", "south", "Đồng Tháp", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.5}),
    ("TGU", "Trường Đại học Tiền Giang", "Tien Giang University", "south", "Tiền Giang", "UBND TỈNH TIỀN GIANG", {"line_spacing": 1.5}),
    ("BLU", "Trường Đại học Bạc Liêu", "Bac Lieu University", "south", "Bạc Liêu", "UBND TỈNH BẠC LIÊU", {"line_spacing": 1.5}),
    ("KGU", "Trường Đại học Kiên Giang", "Kien Giang University", "south", "Kiên Giang", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.5}),
    ("BDU", "Trường Đại học Bình Dương", "Binh Duong University", "south", "Bình Dương", "TRƯỜNG ĐẠI HỌC BÌNH DƯƠNG", {"line_spacing": 1.5}),
    ("TDMU", "Trường Đại học Thủ Dầu Một", "Thu Dau Mot University", "south", "Bình Dương", "UBND TỈNH BÌNH DƯƠNG", {"line_spacing": 1.5}),
    ("EIU", "Trường Đại học Quốc tế Miền Đông", "Eastern International University", "south", "Bình Dương", "TRƯỜNG ĐH QUỐC TẾ MIỀN ĐÔNG", {"body_size_pt": 12.0, "line_spacing": 1.3}),
    ("VGU", "Trường Đại học Việt - Đức", "Vietnamese-German University", "south", "Bình Dương", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"body_size_pt": 12.0, "line_spacing": 1.3}),
    ("DNU-NAI", "Trường Đại học Đồng Nai", "Dong Nai University", "south", "Đồng Nai", "UBND TỈNH ĐỒNG NAI", {"line_spacing": 1.5}),
    ("LHU", "Trường Đại học Lạc Hồng", "Lac Hong University", "south", "Đồng Nai", "TRƯỜNG ĐẠI HỌC LẠC HỒNG", {"line_spacing": 1.3}),
    ("DNTU", "Trường Đại học Công nghệ Đồng Nai", "Dong Nai Technology University", "south", "Đồng Nai", "TRƯỜNG ĐH CÔNG NGHỆ ĐỒNG NAI", {"line_spacing": 1.3}),
    ("BVU", "Trường Đại học Bà Rịa - Vũng Tàu", "Ba Ria - Vung Tau University", "south", "Bà Rịa - Vũng Tàu", "TRƯỜNG ĐH BÀ RỊA - VŨNG TÀU", {"line_spacing": 1.3}),

    # --- COLLEGES & NATIONAL SPECIALIZED ---
    ("RMIT", "Đại học RMIT Việt Nam", "RMIT University Vietnam", "national", "TP.HCM / Hà Nội", "RMIT UNIVERSITY VIETNAM", {
        "margins_cm": {"left": 2.54, "right": 2.54, "top": 2.54, "bottom": 2.54},
        "font_name": "Arial", "body_size_pt": 11.0, "line_spacing": 1.5,
        "first_line_indent_cm": 0.0, "page_number_pos": "top_right",
        "source_type": "standard",
        "note_vi": "Chuẩn quốc tế (RMIT): Lề đều 2.54 cm, Arial 11pt, giãn dòng 1.5, số trang phải trên.",
        "note_en": "International style (RMIT): 2.54 cm margins, Arial 11pt, 1.5 spacing, top-right page numbers.",
    }),
    ("BUP", "Trường Đại học Anh Quốc Việt Nam (BUV)", "British University Vietnam", "national", "Hưng Yên", "BRITISH UNIVERSITY VIETNAM", {
        "margins_cm": {"left": 2.54, "right": 2.54, "top": 2.54, "bottom": 2.54},
        "font_name": "Calibri", "body_size_pt": 11.0, "line_spacing": 1.5,
        "first_line_indent_cm": 0.0, "page_number_pos": "bottom_center",
    }),
    ("PTIT-HCM", "Học viện Công nghệ Bưu chính Viễn thông - Cơ sở TP.HCM", "PTIT HCMC Campus", "south", "TP.HCM", "BỘ THÔNG TIN VÀ TRUYỀN THÔNG", {"line_spacing": 1.3}),
    ("FTU2", "Trường Đại học Ngoại thương - Cơ sở II TP.HCM", "Foreign Trade University - HCMC Campus", "south", "TP.HCM", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {
        "margins_cm": {"left": 3.5, "right": 2.0, "top": 2.5, "bottom": 2.4}, "line_spacing": 1.5, "space_after_pt": 0.0,
    }),
    ("UTC2", "Trường Đại học Giao thông Vận tải - Phân hiệu TP.HCM", "UTC HCMC Campus", "south", "TP.HCM", "BỘ GIÁO DỤC VÀ ĐÀO TẠO", {"line_spacing": 1.3}),
    ("HHT", "Trường Cao đẳng Công nghệ cao Hà Nội", "Hanoi High-Tech College", "national", "Hà Nội", "UBND TP. HÀ NỘI", {"line_spacing": 1.3}),
    ("CKC", "Trường Cao đẳng Kỹ thuật Cao Thắng", "Cao Thang Technical College", "national", "TP.HCM", "BỘ CÔNG THƯƠNG", {"line_spacing": 1.3}),
    ("LTT", "Trường Cao đẳng Kỹ thuật Lý Tự Trọng TP.HCM", "Ly Tu Trong College of HCMC", "national", "TP.HCM", "UBND TP. HỒ CHÍ MINH", {"line_spacing": 1.3}),
    ("HITU", "Trường Cao đẳng Công thương TP.HCM", "HCM City Industry and Trade College", "national", "TP.HCM", "BỘ CÔNG THƯƠNG", {"line_spacing": 1.3}),
    ("FPoly", "Trường Cao đẳng FPT Polytechnic", "FPT Polytechnic College", "national", "Toàn quốc", "FPT POLYTECHNIC", {"body_size_pt": 12.0, "line_spacing": 1.3}),
    ("HMC", "Trường Cao đẳng Y tế Hà Nội", "Hanoi Medical College", "national", "Hà Nội", "UBND TP. HÀ NỘI", {"line_spacing": 1.5}),
    ("LILAMA2", "Trường Cao đẳng Công nghệ Quốc tế LILAMA-2", "LILAMA-2 International Technology College", "national", "Đồng Nai", "BỘ XÂY DỰNG", {"line_spacing": 1.3}),
    ("VKBD", "Trường Cao đẳng Việt Nam - Hàn Quốc Bình Dương", "Vietnam-Korea Vocational College Binh Duong", "national", "Bình Dương", "UBND TỈNH BÌNH DƯƠNG", {"line_spacing": 1.3}),
    ("CTEC", "Trường Cao đẳng Cần Thơ", "Can Tho College", "national", "Cần Thơ", "UBND TP. CẦN THƠ", {"line_spacing": 1.5}),
]


def build_records() -> list[dict]:
    records: list[dict] = []
    seen: set[str] = set()
    for code, name_vi, name_en, region, city, ministry, overrides in SCHOOLS:
        uni_id = code.lower()
        assert uni_id not in seen, f"Duplicate id: {uni_id}"
        seen.add(uni_id)
        item = {
            "id": uni_id,
            "code": code,
            "name_vi": name_vi,
            "name_en": name_en,
            "region": region,
            "city": city,
            "ministry_label": ministry,
            "header_text": f"{name_vi}",
            **DEFAULT_RULE,
        }
        item.update(overrides)
        records.append(item)
    return records


def main() -> None:
    out_path = Path(__file__).parent / "data" / "universities.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    records = build_records()
    with out_path.open("w", encoding="utf-8") as fh:
        json.dump(records, fh, ensure_ascii=False, indent=2)
    print(f"Generated {len(records)} university presets -> {out_path}")


if __name__ == "__main__":
    main()
