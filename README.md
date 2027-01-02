# DocuQuicker v2.0

Ứng dụng desktop viết bằng **Python + PySide6 + python-docx** giúp chuẩn hóa báo cáo thô (`.docx`, `.txt`, `.md`) thành báo cáo học thuật chính thống cho **164 trường đại học, học viện và cao đẳng tại Việt Nam** — **không cần chỉnh tay thông số**.

## Tính năng nổi bật (v2.0)

- **1-Click Zero-Config**: Chọn trường → kéo thả tệp → nhấn **Chuẩn hóa ngay**. Lề trang, font chữ, cỡ chữ, giãn dòng, thụt đầu dòng và vị trí số trang được tự động áp dụng theo trường đã chọn.
- **Thư viện 164 trường Việt Nam**: Phân nhóm theo Miền Bắc, Miền Trung & Tây Nguyên, Miền Nam và Khối Quốc gia / Cao đẳng (`docuquick/data/universities.json`).
  - Tìm kiếm nhanh **không phân biệt dấu tiếng Việt**.
  - **Xem trước logo trực tiếp**, hỗ trợ **tải logo tự động 1-click** và đi kèm **142 logo sắc nét đã cache sẵn** trong `docuquick/data/logos/`.
  - Các trường đã đối chiếu công khai (như **HUST, HCMUT, NEU, UEH, FTU, UET, PTIT, FPT, DUT, UIT, CTU**) được gắn nhãn **Chuẩn công bố**.
  - Các trường còn lại áp dụng **Chuẩn học thuật VN** (khổ A4, Times New Roman 13pt, lề 3.5/2.0/2.5/2.5 cm) và được gắn nhãn minh bạch.
- **Setting up trang bìa & A4 Live Preview (Menu 2)**:
  - Nhập thông tin bìa (**Tên đề tài**, **Khoa/Viện**, **SVTH**, **GVHD**, **Thành phố**) và xem trước **khung A4 trực tiếp** theo thời gian thực.
  - Chọn **viền trang có sẵn trong Word** (`Double`, `Single`, `Thick-Thin`, `Triple`, `Wave`, `3D Emboss`, `Không khung`), tùy chỉnh **màu viền bằng mã Hex hoặc bảng màu**, hoặc dùng file bìa `.docx` có sẵn.
- **Hai trang bìa giống hệt nhau (Mặt 1 & Mặt 2)**: Tự động dựng cả bìa chính và bìa phụ chuẩn trường, chèn logo trường sắc nét, ghim dòng `Thành phố, năm` sát mép dưới trang bìa và hiển thị viền ở trang đầu tiên.
- **Tự động sinh Lời cảm ơn**: Tự động chèn trang **LỜI CẢM ƠN / ACKNOWLEDGMENTS** nếu bản nháp chưa có, hoặc giữ nguyên toàn bộ nội dung nếu đã có sẵn.
- **Tự động xoay trang ngang (Landscape)**: Tự động chuyển section sang khổ ngang cho **ảnh rộng** và **bảng rộng (`>= 6` cột)** nhưng vẫn giữ **số trang liên tục**.
- **Mục lục & Danh mục tự động**: Tự động điền nội dung cho **Mục lục (TOC)**, **Danh mục Bảng** và **Danh mục Hình** kèm dấu chấm dẫn (dot leaders), số trang và bật cờ `updateFields=true` để Word cập nhật khi mở.
- **Bảo toàn định dạng học thuật gốc**: Giữ nguyên **in đậm / in nghiêng / gạch chân**, **siêu liên kết (hyperlink) có thể nhấp**, và **công thức toán học OMML**.
- **Kiểm tra & tự sửa thông minh (Smart Audit & Auto-Fix)**:
  - Tự động đánh số lại chú thích (caption) và đồng bộ tham chiếu chéo (cross-reference).
  - Bật `tblHeader` (lặp tiêu đề bảng khi qua trang) và `cantSplit` (tránh cắt dòng bảng giữa hai trang).
  - Cảnh báo font chữ cũ (legacy fonts), footnote và đối tượng đồ họa VML.
- **Đa ngôn ngữ trực tiếp (Live i18n)**: Chuyển đổi tức thì giữa **Tiếng Việt**, **English**, **日本語**, và **中文**.
- **Giao diện hiện đại Light / Dark Mode**: Thiết kế bằng PySide6 QSS, hỗ trợ kéo-thả tệp, chế độ **Xử lý hàng loạt (Batch Mode)** và **Tạo Ticket hỗ trợ / Báo lỗi** (gửi qua Email hoặc GitHub Issues).
- **Dọn dẹp & cấu trúc bản nháp thô**:
  - Tự động dọn khoảng trắng kép, dòng trống thừa và khoảng trắng sai trước dấu câu.
  - Tự động nhận diện `CHƯƠNG`, `1.1`, `1.1.1`, `Bảng/Hình`, danh mục đầu dòng và `TÀI LIỆU THAM KHẢO`.
  - Tách section tự động để đánh số trang **La Mã (`i, ii, iii`)** cho phần đầu và **Ả Rập (`1, 2, 3`)** cho phần nội dung.
  - Chuẩn hóa bảng biểu với viền học thuật và hàng tiêu đề nổi bật.

## Cài đặt & Chạy

```powershell
pip install -r requirements.txt
python main.py
```

## Chạy kiểm thử tự động

```powershell
python tests/test_docuquick.py
```

## Đóng gói file thực thi Windows (`.exe`)

Cài đặt `PyInstaller` (nếu chưa có), sau đó chạy script đóng gói:

```powershell
pip install pyinstaller
python build_exe.py
```

Tệp thực thi đơn độc lập sau khi build sẽ nằm tại `dist/DocuQuicker.exe` (đã gộp sẵn toàn bộ DLL, dữ liệu 164 trường và bộ 142 logo).

## Cấu trúc thư mục

- `main.py` — Điểm khởi chạy ứng dụng PySide6
- `build_exe.py` — Script đóng gói ứng dụng Windows (`.exe`) bằng PyInstaller
- `docuquick/i18n.py` — Từ điển đa ngôn ngữ (`vi`, `en`, `ja`, `zh`)
- `docuquick/universities.py` — Bộ nạp, tìm kiếm không dấu & quản lý logo trường
- `docuquick/data/universities.json` — Cơ sở dữ liệu 164 trường tại Việt Nam
- `docuquick/data/logos/` — Bộ 142 logo trường đại học sắc nét đã cache sẵn
- `docuquick/processor.py` — Engine chuyển đổi báo cáo thô → `.docx` chuẩn trường
- `docuquick/sample_generator.py` — Tạo báo cáo thô mẫu để thử nhanh
- `docuquick/theme.py` — Giao diện Light / Dark QSS hiện đại
- `docuquick/ui/main_window.py` — Giao diện chính 4 trang (Chuẩn hóa, Thư viện trường, Xử lý hàng loạt, Cài đặt)
- `tests/test_docuquick.py` — Bộ kiểm thử tự động

## Phát hành (Release)

### v2.0 (2027-01-02)
- Ứng dụng desktop PySide6 + python-docx chuẩn hóa báo cáo học thuật cho 164 trường VN.
- Thư viện 164 trường, tìm kiếm không dấu, 142 logo cache sẵn.
- Trang bìa kép (Mặt 1 & Mặt 2), viền tùy chỉnh, logo trường, xem trước A4 trực tiếp.
- Tự động xoay Landscape cho ảnh rộng / bảng ≥6 cột, giữ số trang liên tục.
- Mục lục, Danh mục Bảng, Danh mục Hình tự động với dot leaders & updateFields.
- Smart Audit & Auto-Fix: đánh số lại caption, đồng bộ cross-reference, cảnh báo font cũ/footnote/VML.
- Đa ngôn ngữ (vi/en/ja/zh), Light/Dark mode, Batch Mode, Ticket hỗ trợ.
