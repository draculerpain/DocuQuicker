"""Automated verification tests for DocuQuick v2.0."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from docx import Document

from docuquick.i18n import LANGUAGES, TRANSLATIONS
from docuquick.processor import CoverInfo, ProcessOptions, process_report
from docuquick.sample_generator import create_sample_raw_report
from docuquick.universities import filter_universities, load_universities


def test_universities_database() -> None:
    unis = load_universities()
    assert len(unis) == 164, f"Expected 164 universities nationwide, got {len(unis)}"
    ids = {u.id for u in unis}
    assert len(ids) == len(unis), "Duplicate university IDs found"

    for u in unis:
        for side in ("left", "right", "top", "bottom"):
            assert 1.0 <= u.margins_cm[side] <= 5.0, f"Invalid {side} margin for {u.code}"
        assert 9.0 <= u.body_size_pt <= 16.0
        assert 1.0 <= u.line_spacing <= 2.5

    assert len(filter_universities(unis, query="HUST")) >= 1
    assert len(filter_universities(unis, region="south")) >= 20
    # Accent-insensitive Vietnamese search checks
    assert any(u.code == "HCMUSSH" for u in filter_universities(unis, query="nhan van"))
    assert any(u.code == "HUST" for u in filter_universities(unis, query="bach khoa"))
    assert any(u.code == "NEU" for u in filter_universities(unis, query="kinh te quoc dan"))
    print(f"[PASS] Universities DB: {len(unis)} valid institutions (accent-insensitive search OK)")


def test_i18n_parity() -> None:
    base_keys = set(TRANSLATIONS["vi"].keys())
    for lang in LANGUAGES:
        keys = set(TRANSLATIONS[lang].keys())
        missing = base_keys - keys
        assert not missing, f"Language '{lang}' missing keys: {missing}"
    print(f"[PASS] i18n parity across {list(LANGUAGES.keys())} ({len(base_keys)} keys each)")


def test_processor_docx_and_txt() -> None:
    unis = {u.code: u for u in load_universities()}
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        sample = create_sample_raw_report(tmp_path / "raw_sample.docx")

        for code in ("HUST", "HCMUT", "UEH", "FTU", "RMIT"):
            preset = unis[code]
            out = tmp_path / f"out_{code}.docx"
            res = process_report(
                input_path=sample,
                preset=preset,
                output_path=out,
                cover=CoverInfo(
                    title="Hệ thống chuẩn hóa báo cáo tự động",
                    author="Nguyễn Văn A - 20210001",
                    advisor="TS. Trần Thị B",
                    faculty="Khoa Công nghệ Thông tin",
                ),
                options=ProcessOptions(),
            )
            assert out.exists() and out.stat().st_size > 5000
            assert res.chapters_count >= 2
            assert res.headings_count >= 3
            assert res.tables_count == 1
            assert res.images_count == 1
            assert res.landscape_pages_count == 1
            assert res.captions_count >= 2
            assert res.references_count >= 3
            assert res.cleaned_issues > 0

            # Verify Landscape section exists for wide chart AND trailing section is restored to Portrait!
            doc = Document(str(out))
            from docx.enum.section import WD_ORIENT
            orientations = [s.orientation for s in doc.sections]
            assert WD_ORIENT.LANDSCAPE in orientations, "Expected auto-rotated Landscape section for wide image"
            last_sec = doc.sections[-1]
            assert last_sec.orientation == WD_ORIENT.PORTRAIT, "Expected Portrait restored for content after wide image"
            assert abs(last_sec.left_margin.cm - preset.margins_cm["left"]) < 0.05
            assert abs(last_sec.right_margin.cm - preset.margins_cm["right"]) < 0.05
            assert abs(last_sec.top_margin.cm - preset.margins_cm["top"]) < 0.05
            assert abs(last_sec.bottom_margin.cm - preset.margins_cm["bottom"]) < 0.05
            assert len(doc.inline_shapes) == 1
            # Landscape printable width is 29.7 - 2.5 - 2.5 = 24.7 cm
            assert doc.inline_shapes[0].width.cm <= 24.7 + 0.05

        # Also test plain .md/.txt input
        txt_in = tmp_path / "draft.md"
        txt_in.write_text(
            "# CHƯƠNG 1: GIỚI THIỆU\n\n## 1.1. Bối cảnh\nNội dung thử nghiệm , có khoảng trắng thừa  .\n\n- Mục một\n- Mục hai\n",
            encoding="utf-8",
        )
        txt_out = tmp_path / "draft_out.docx"
        res_txt = process_report(txt_in, unis["NEU"], output_path=txt_out)
        assert txt_out.exists()
        assert res_txt.chapters_count == 1
        assert res_txt.headings_count >= 1

        # Test English Graduation Thesis cover & TOC generation
        en_in = tmp_path / "en_thesis.md"
        en_in.write_text(
            "ABSTRACT\nThis thesis studies automated formatting.\n\n"
            "CHAPTER 1: INTRODUCTION\n"
            "1.1. Background\nFormatting academic reports manually takes too long .\n\n"
            "1.1.1. Objectives\n- Support graduation theses and capstone projects.\n\n"
            "REFERENCES\n[1] Smith, J. (2025). Automated Document Layout.\n",
            encoding="utf-8",
        )
        en_out = tmp_path / "en_thesis_out.docx"
        res_en = process_report(
            en_in,
            unis["HUST"],
            output_path=en_out,
            cover=CoverInfo(
                title="Automated Academic Report Formatting",
                author="Nguyen Van A - 20210001",
                advisor="Dr. Tran Thi B",
                faculty="School of Information and Communication Technology",
                report_kind="thesis",
                report_lang="en",
            ),
        )
        assert en_out.exists()
        assert res_en.chapters_count == 1
        assert res_en.headings_count >= 3
        assert res_en.references_count == 1
        en_doc = Document(str(en_out))
        all_text = "\n".join(p.text for p in en_doc.paragraphs)
        assert "GRADUATION THESIS" in all_text
        assert "TABLE OF CONTENTS" in all_text
        assert "HANOI UNIVERSITY OF SCIENCE AND TECHNOLOGY" in all_text

        # Test smart edge-case audit + auto-renumbering (Hình 1.3 -> 1.15 + cross-ref sync!)
        edge_in = tmp_path / "edge_cases.md"
        edge_in.write_text(
            "CHƯƠNG 1: KHẢO SÁT\n"
            "1.1. Mở đầu\n"
            "Như thể hiện ở Hình 1.15 và theo Bảng 9.9, hệ thống đạt hiệu quả cao [5].\n"
            "1.3. Phần bị nhảy số\n"
            "Hình 1.1: Sơ đồ A\n"
            "Hình 1.2: Sơ đồ B\n"
            "Hình 1.15: Sơ đồ bị nhảy số\n"
            "TÀI LIỆU THAM KHẢO\n"
            "[1] Nguồn một.\n"
            "[3] Nguồn ba bị nhảy số.\n",
            encoding="utf-8",
        )
        edge_out = tmp_path / "edge_out.docx"
        res_edge = process_report(
            edge_in,
            unis["HUST"],
            output_path=edge_out,
            options=ProcessOptions(auto_renumber_captions=True),
        )
        assert res_edge.renumbered_count == 1, f"Expected 1 renumbered caption, got {res_edge.renumbered_count}"
        edge_doc = Document(str(edge_out))
        edge_text = "\n".join(p.text for p in edge_doc.paragraphs)
        assert "Hình 1.3: Sơ đồ bị nhảy số" in edge_text, "Caption should be auto-renumbered to Hình 1.3"
        assert "Hình 1.15" not in edge_text, "Old Hình 1.15 cross-reference should be synced to Hình 1.3"
        assert "xem Hình 1.3" in edge_text or "ở Hình 1.3" in edge_text
        w_joined = "\n".join(res_edge.warnings)
        assert "1.15" in w_joined
        assert "9.9" in w_joined
        assert "1.3" in w_joined
        assert "[5]" in w_joined

        # Verify tblHeader & cantSplit on styled tables AND auto-update PAGE/TOC fields
        sample_out_doc = Document(str(tmp_path / "out_HUST.docx"))
        from docx.oxml.ns import qn
        content_tbl = sample_out_doc.tables[-1]
        assert content_tbl.rows[0]._tr.find(".//" + qn("w:tblHeader")) is not None
        assert content_tbl.rows[0]._tr.find(".//" + qn("w:cantSplit")) is not None
        sample_text = "\n".join(p.text for p in sample_out_doc.paragraphs)
        assert "DANH MỤC BẢNG BIỂU" in sample_text
        assert "DANH MỤC HÌNH ẢNH" in sample_text

        # Verify auto-updateFields enabled in settings.xml & section page numbering XML
        upd = sample_out_doc.settings.element.find(qn("w:updateFields"))
        assert upd is not None and upd.get(qn("w:val")) == "true"
        # Section 0 = cover, Section 1 = front matter (lowerRoman start=1), Section 2 = body (decimal start=1)
        s1_pg = sample_out_doc.sections[1]._sectPr.find(qn("w:pgNumType"))
        assert s1_pg is not None and s1_pg.get(qn("w:fmt")) == "lowerRoman" and s1_pg.get(qn("w:start")) == "1"
        s2_pg = sample_out_doc.sections[2]._sectPr.find(qn("w:pgNumType"))
        assert s2_pg is not None and s2_pg.get(qn("w:fmt")) == "decimal" and s2_pg.get(qn("w:start")) == "1"
        # Landscape & resumed Portrait sections must NOT reset w:start
        for s_cont in sample_out_doc.sections[3:]:
            sc_pg = s_cont._sectPr.find(qn("w:pgNumType"))
            assert sc_pg is not None and sc_pg.get(qn("w:fmt")) == "decimal" and sc_pg.get(qn("w:start")) is None
        # Ensure PAGE field instruction exists in body footer/header
        body_sec = sample_out_doc.sections[2]
        hf_xml = body_sec.footer._element.xml + body_sec.header._element.xml
        assert "PAGE" in hf_xml and 'w:dirty="true"' in hf_xml

        # Test legacy .doc & corrupt .docx friendly error handling
        fake_doc = tmp_path / "old.doc"
        fake_doc.write_bytes(b"legacy doc")
        try:
            process_report(fake_doc, unis["HUST"], output_path=tmp_path / "old_out.docx")
            raise AssertionError("Expected ValueError for .doc")
        except ValueError as exc:
            assert ".doc" in str(exc)

        corrupt_docx = tmp_path / "broken.docx"
        corrupt_docx.write_bytes(b"not a real zip")
        try:
            process_report(corrupt_docx, unis["HUST"], output_path=tmp_path / "broken_out.docx")
            raise AssertionError("Expected ValueError for corrupt .docx")
        except ValueError as exc:
            assert ".docx" in str(exc)

        # Test wide table (>= 6 cols) auto-rotates to Landscape and restores Portrait
        wide_in = tmp_path / "wide_tbl.docx"
        wd = Document()
        wd.add_paragraph("CHƯƠNG 1: DỮ LIỆU")
        wd.add_paragraph("Bảng 1.1: Tổng hợp số liệu 6 cột")
        wt = wd.add_table(rows=2, cols=6)
        for c in range(6):
            wt.rows[0].cells[c].text = f"Cột {c + 1}"
            wt.rows[1].cells[c].text = f"Giá trị {c + 1}"
        wd.add_paragraph("Nhận xét sau bảng rộng.")
        wd.save(str(wide_in))

        wide_out = tmp_path / "wide_tbl_out.docx"
        res_wide = process_report(wide_in, unis["HUST"], output_path=wide_out)
        assert res_wide.landscape_pages_count == 1
        wd_out = Document(str(wide_out))
        assert WD_ORIENT.LANDSCAPE in [s.orientation for s in wd_out.sections]
        assert wd_out.sections[-1].orientation == WD_ORIENT.PORTRAIT

        # Test dual identical cover pages (Mặt 1 & Mặt 2) with school logo image
        from docuquick.sample_generator import _make_sample_chart_png
        logo_file = tmp_path / "logo.png"
        logo_file.write_bytes(_make_sample_chart_png(220, 220))
        logo_out = tmp_path / "dual_cover_out.docx"
        process_report(
            sample,
            unis["HCMUT"],
            output_path=logo_out,
            cover=CoverInfo(
                title="Đồ án tốt nghiệp chuẩn đôi trang bìa",
                author="Trần Văn B - 2110001",
                advisor="TS. Lê Thị C",
                faculty="Khoa Khoa học và Kỹ thuật Máy tính",
                report_kind="capstone",
                logo_path=str(logo_file),
            ),
        )
        logo_doc = Document(str(logo_out))
        logo_all_text = "\n".join(p.text for p in logo_doc.paragraphs)
        # School name and title must appear EXACTLY twice on the two identical covers
        assert logo_all_text.count("ĐỒ ÁN TỐT NGHIỆP CHUẨN ĐÔI TRANG BÌA") == 2
        assert logo_all_text.count("ĐỒ ÁN TỐT NGHIỆP\n") >= 2
        # 2 cover logos + 1 body chart image = 3 inline shapes
        assert len(logo_doc.inline_shapes) == 3

        # Test inline Bold/Italic/Underline, Hyperlink, OMML Math preservation + caption list dot leaders
        from docx.opc.constants import RELATIONSHIP_TYPE as RT
        from docx.oxml import parse_xml
        from docx.oxml.ns import nsdecls

        rich_in = tmp_path / "rich_math.docx"
        rd = Document()
        rd.add_paragraph("CHƯƠNG 1: PHƯƠNG PHÁP")
        p_rich = rd.add_paragraph()
        r_plain = p_rich.add_run("Thuật toán ")
        r_bold = p_rich.add_run("DocuQuick")
        r_bold.bold = True
        p_rich.add_run(" sử dụng ")
        r_ital = p_rich.add_run("machine learning")
        r_ital.italic = True
        p_rich.add_run(" và ")
        r_und = p_rich.add_run("chuẩn hóa tự động")
        r_und.underline = True
        p_rich.add_run(" tham khảo tại ")
        hl_rid = rd.part.relate_to("https://example.com/docs", RT.HYPERLINK, is_external=True)
        hl_xml = parse_xml(
            f'<w:hyperlink {nsdecls("w", "r")} r:id="{hl_rid}">'
            "<w:r><w:t>trang tài liệu</w:t></w:r></w:hyperlink>"
        )
        p_rich._p.append(hl_xml)

        p_math = rd.add_paragraph()
        p_math.add_run("Phương trình: ")
        omath = parse_xml(
            f'<m:oMath {nsdecls("m")}><m:r><m:t>E=mc^2</m:t></m:r></m:oMath>'
        )
        p_math._p.append(omath)

        rd.add_paragraph("Bảng 1.1: Số liệu kiểm thử")
        rt = rd.add_table(rows=2, cols=2)
        rt.rows[0].cells[0].text = "A"
        rt.rows[0].cells[1].text = "B"
        rt.rows[1].cells[0].text = "1"
        rt.rows[1].cells[1].text = "2"
        rd.save(str(rich_in))

        rich_out = tmp_path / "rich_out.docx"
        res_rich = process_report(rich_in, unis["HUST"], output_path=rich_out)
        assert res_rich.has_math is True
        ro_doc = Document(str(rich_out))
        ro_xml = ro_doc.element.body.xml
        assert "m:oMath" in ro_xml and "E=mc^2" in ro_xml
        assert "w:hyperlink" in ro_xml
        # Verify bold/italic/underline survived inside the formatted body paragraph
        found_b = found_i = found_u = False
        for p in ro_doc.paragraphs:
            if "DocuQuick" in p.text and "machine learning" in p.text:
                for run in p.runs:
                    if "DocuQuick" in run.text and run.bold:
                        found_b = True
                    if "machine learning" in run.text and run.italic:
                        found_i = True
                    if "chuẩn hóa tự động" in run.text and run.underline:
                        found_u = True
        assert found_b and found_i and found_u, f"Missing inline styles: b={found_b} i={found_i} u={found_u}"
        # Verify List of Tables contains dot-leader tab + page number
        assert any(p.text.startswith("Bảng 1.1: Số liệu kiểm thử\t") for p in ro_doc.paragraphs)

        # Test corrupt image blob fails gracefully with placeholder & warning
        from docuquick.processor import _style_image
        test_doc = Document()
        img_warnings: list[str] = []
        ok = _style_image(test_doc, (b"corrupt-bytes", 10.0, 5.0), unis["HUST"], warnings_out=img_warnings)
        assert ok is False
        assert len(img_warnings) == 1
        assert "Không thể nhúng" in test_doc.paragraphs[-1].text

    print("[PASS] DOCX & MD/TXT processor + production hardening verified across HUST, HCMUT, UEH, FTU, RMIT, NEU")


def test_gui_offscreen_smoke() -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    from docuquick.ui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    assert win.school_combo.count() == len(win.universities)

    # Switch languages live
    for idx in range(win.lang_combo.count()):
        win.lang_combo.setCurrentIndex(idx)
        app.processEvents()

    # Toggle dark mode and back
    win._toggle_theme()
    assert win.dark_mode is True
    win._toggle_theme()
    assert win.dark_mode is False

    # Switch pages
    for page_idx in range(5):
        win._switch_page(page_idx)
        app.processEvents()

    win.close()
    print("[PASS] PySide6 MainWindow offscreen smoke test passed")


if __name__ == "__main__":
    test_universities_database()
    test_i18n_parity()
    test_processor_docx_and_txt()
    test_gui_offscreen_smoke()
    print("ALL TESTS PASSED!")
