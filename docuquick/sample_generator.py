"""Creates a messy sample Vietnamese raw report (.docx) for testing and demos."""

from __future__ import annotations

import io
import struct
import zlib
from pathlib import Path

from docx import Document
from docx.shared import Cm


def _make_sample_chart_png(width: int = 640, height: int = 260) -> bytes:
    """Create a clean bar-chart PNG using only Python stdlib (no Pillow needed)."""
    rows = bytearray()
    bg = (248, 250, 252)
    axis = (51, 65, 85)
    bars = [
        (90, 190, 50, (148, 163, 184)),   # Manual Word (tall)
        (270, 370, 155, (96, 165, 250)),  # Old macro (medium)
        (450, 550, 215, (37, 99, 235)),   # DocuQuick (super fast!)
    ]
    for y in range(height):
        rows.append(0)  # PNG filter type 0
        for x in range(width):
            color = bg
            if (x == 55 and 25 <= y <= 230) or (y == 230 and 55 <= x <= 600):
                color = axis
            else:
                for x0, x1, y_top, bc in bars:
                    if x0 <= x <= x1 and y_top <= y < 230:
                        color = bc
                        break
            rows.extend(color)

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(rows), level=6)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def create_sample_raw_report(target_path: Path) -> Path:
    doc = Document()
    raw_lines = [
        "LỜI CẢM ƠN",
        "Em xin chân thành gửi lời cảm ơn sâu sắc đến quý thầy cô   và gia đình đã luôn hỗ trợ , động viên trong suốt quá trình thực hiện báo cáo này .",
        "",
        "",
        "TÓM TẮT",
        "Báo cáo này trình bày quá trình phân tích , thiết kế và xây dựng hệ thống quản lý học tập thông minh hỗ trợ sinh viên tự động hóa việc chuẩn hóa tài liệu học thuật .",
        "",
        "CHƯƠNG 1: TỔNG QUAN ĐỀ TÀI",
        "1.1. Lý do chọn đề tài",
        "Trong môi trường đại học tại Việt Nam ,   việc trình bày báo cáo , đồ án và khóa luận tốt nghiệp đúng chuẩn của từng trường là yêu cầu bắt buộc . Tuy nhiên , sinh viên thường mất rất nhiều thời gian chỉnh lề , font chữ , giãn dòng và đánh số trang thủ công .",
        "",
        "1.2. Mục tiêu nghiên cứu",
        "- Tự động hóa hoàn toàn quá trình chuẩn hóa định dạng báo cáo .",
        "- Hỗ trợ 164 trường đại học, học viện và cao đẳng trên toàn quốc.",
        "- Cung cấp giao diện đa ngôn ngữ thân thiện, dễ sử dụng.",
        "",
        "1.2.1. Phạm vi áp dụng",
        "Hệ thống xử lý tốt các tệp báo cáo dạng .docx , .txt và .md được nhập trực tiếp từ bản nháp thô của sinh viên .",
        "",
        "CHƯƠNG 2: KẾT QUẢ THỰC NGHIỆM",
        "2.1. So sánh hiệu năng chuẩn hóa",
        "Bảng 2.1: Thời gian xử lý báo cáo trung bình",
    ]
    for line in raw_lines:
        doc.add_paragraph(line)

    # Add a messy unstyled table
    table = doc.add_table(rows=4, cols=3)
    data = [
        ["Phương pháp", "Thời gian trung bình", "Độ chính xác"],
        ["Chỉnh tay trên Word", "45 - 60 phút", "Phụ thuộc người dùng"],
        ["Dùng macro cũ", "10 - 15 phút", "Trung bình"],
        ["DocuQuick v2.0", "< 3 giây", "Cao & đồng nhất"],
    ]
    for r, row_vals in enumerate(data):
        for c, val in enumerate(row_vals):
            table.rows[r].cells[c].text = val

    # Add an oversized wide chart (2.46 aspect ratio -> auto-rotates to Landscape!)
    img_para = doc.add_paragraph()
    img_para.add_run().add_picture(io.BytesIO(_make_sample_chart_png()), width=Cm(19.0))

    outro = [
        "Hình 2.1: Biểu đồ so sánh thời gian chuẩn hóa trước và sau khi dùng DocuQuick",
        "Sau khi hoàn tất biểu đồ trên trang xoay ngang , phần nội dung nhận xét phía sau tự động quay lại khổ dọc chuẩn của trường và tiếp tục đánh số trang liền mạch .",
        "TÀI LIỆU THAM KHẢO",
        "[1] Bộ Giáo dục và Đào tạo (2024), Hướng dẫn trình bày khóa luận tốt nghiệp đại học.",
        "[2] Nghị định 30/2020/NĐ-CP về công tác văn thư và thể thức trình bày văn bản.",
        "[3] Python-docx Documentation, https://python-docx.readthedocs.io/.",
    ]
    for line in outro:
        doc.add_paragraph(line)

    target_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(target_path))
    return target_path
