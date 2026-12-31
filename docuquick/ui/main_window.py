"""Main PySide6 application window for DocuQuicker v2.0."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from docuquick import __app_name__, __version__
from docuquick.fetch_logos import fetch_single_logo, find_local_logo, save_logo_to_cache
from docuquick.i18n import LANGUAGES, Translator
from docuquick.processor import (
    CoverInfo,
    ProcessOptions,
    ProcessResult,
    default_output_path,
    process_report,
)
from docuquick.sample_generator import create_sample_raw_report
from docuquick.theme import DARK_QSS, LIGHT_QSS
from docuquick.universities import UniversityPreset, filter_universities, load_universities

SUPPORTED_EXTS = {".docx", ".txt", ".md"}


class DropZone(QFrame):
    """Drag-and-drop file selector frame."""

    file_dropped = Signal(Path)
    clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(130)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(6)

        self.icon_label = QLabel("📄")
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_label.setStyleSheet("font-size: 30px;")

        self.title_label = QLabel()
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setStyleSheet("font-size: 14px; font-weight: 700;")

        self.subtitle_label = QLabel()
        self.subtitle_label.setObjectName("mutedLabel")
        self.subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(self.icon_label)
        layout.addWidget(self.title_label)
        layout.addWidget(self.subtitle_label)

    def _set_drag_active(self, active: bool) -> None:
        self.setProperty("dragActive", "true" if active else "false")
        self.style().unpolish(self)
        self.style().polish(self)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if Path(url.toLocalFile()).suffix.lower() in SUPPORTED_EXTS:
                    self._set_drag_active(True)
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dragLeaveEvent(self, event) -> None:
        self._set_drag_active(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        self._set_drag_active(False)
        for url in event.mimeData().urls():
            path = Path(url.toLocalFile())
            if path.is_file() and path.suffix.lower() in SUPPORTED_EXTS:
                self.file_dropped.emit(path)
                event.acceptProposedAction()
                return
        event.ignore()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class FormatWorker(QThread):
    """Background worker for single or batch report formatting."""

    finished_one = Signal(object)
    progress = Signal(int, int)
    failed = Signal(str)
    all_done = Signal(list)

    def __init__(
        self,
        files: list[Path],
        preset: UniversityPreset,
        output_dir: Path | None,
        cover: CoverInfo,
        options: ProcessOptions,
    ) -> None:
        super().__init__()
        self.files = files
        self.preset = preset
        self.output_dir = output_dir
        self.cover = cover
        self.options = options

    def run(self) -> None:
        results: list[ProcessResult] = []
        total = len(self.files)
        try:
            for idx, fpath in enumerate(self.files, start=1):
                out_path = default_output_path(fpath, output_dir=self.output_dir, uni_code=self.preset.code)
                res = process_report(
                    input_path=fpath,
                    preset=self.preset,
                    output_path=out_path,
                    cover=self.cover,
                    options=self.options,
                )
                results.append(res)
                self.finished_one.emit(res)
                self.progress.emit(idx, total)
            self.all_done.emit(results)
        except Exception as exc:
            self.failed.emit(str(exc))


class LogoFetchWorker(QThread):
    """Fetch a single school logo in the background without freezing the UI."""

    done = Signal(object)

    def __init__(self, preset: UniversityPreset) -> None:
        super().__init__()
        self.preset = preset

    def run(self) -> None:
        try:
            path = fetch_single_logo(self.preset)
            self.done.emit(path)
        except Exception:
            self.done.emit(None)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.tr_mgr = Translator("vi")
        self.dark_mode = False
        self.universities: list[UniversityPreset] = load_universities()
        self.filtered_universities: list[UniversityPreset] = list(self.universities)
        self.selected_preset: UniversityPreset | None = self.universities[0] if self.universities else None
        self.selected_file: Path | None = None
        self.selected_logo: Path | None = None
        self.last_output_path: Path | None = None
        self.batch_files: list[Path] = []
        self.default_output_dir: Path | None = None
        self._worker: FormatWorker | None = None
        self._logo_worker: LogoFetchWorker | None = None

        self.setWindowTitle(f"{__app_name__} v{__version__}")
        self.resize(1280, 810)
        self.setMinimumSize(1040, 700)

        self._build_ui()
        self._apply_theme()
        self._retranslate_ui()
        self._refresh_school_combo()
        self._populate_library_table()
        self._update_preset_card()

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)

        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ---- SIDEBAR ----
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(240)
        sb = QVBoxLayout(sidebar)
        sb.setContentsMargins(16, 22, 16, 18)
        sb.setSpacing(8)

        brand_row = QHBoxLayout()
        self.brand_label = QLabel(f"✦ {__app_name__}")
        self.brand_label.setObjectName("brandTitle")
        brand_row.addWidget(self.brand_label)
        brand_row.addStretch()
        sb.addLayout(brand_row)

        self.schools_badge = QLabel()
        self.schools_badge.setObjectName("brandBadge")
        self.schools_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sb.addWidget(self.schools_badge)
        sb.addSpacing(18)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_buttons: list[QPushButton] = []
        for idx in range(5):
            btn = QPushButton()
            btn.setObjectName("navBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.nav_group.addButton(btn, idx)
            self.nav_buttons.append(btn)
            sb.addWidget(btn)
        self.nav_buttons[0].setChecked(True)
        self.nav_group.idClicked.connect(self._switch_page)

        sb.addStretch()

        self.sb_lang_caption = QLabel()
        self.sb_lang_caption.setObjectName("sidebarCaption")
        sb.addWidget(self.sb_lang_caption)

        self.lang_combo = QComboBox()
        self.lang_combo.setObjectName("sidebarCombo")
        for code, label in LANGUAGES.items():
            self.lang_combo.addItem(label, code)
        self.lang_combo.currentIndexChanged.connect(self._on_language_changed)
        sb.addWidget(self.lang_combo)

        sb.addSpacing(6)
        self.theme_btn = QPushButton()
        self.theme_btn.setObjectName("themeToggleBtn")
        self.theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_btn.clicked.connect(self._toggle_theme)
        sb.addWidget(self.theme_btn)

        outer.addWidget(sidebar)

        # ---- MAIN STACK ----
        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_format_page())
        self.stack.addWidget(self._build_cover_setup_page())
        self.stack.addWidget(self._build_library_page())
        self.stack.addWidget(self._build_batch_page())
        self.stack.addWidget(self._build_settings_page())
        outer.addWidget(self.stack, 1)

    def _build_format_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        container = QWidget()
        container.setObjectName("scrollContent")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        # Header
        self.hero_title = QLabel()
        self.hero_title.setObjectName("pageTitle")
        self.hero_desc = QLabel()
        self.hero_desc.setObjectName("pageSubtitle")
        self.hero_desc.setWordWrap(True)
        layout.addWidget(self.hero_title)
        layout.addWidget(self.hero_desc)

        # Two-column workspace
        grid = QGridLayout()
        grid.setSpacing(14)
        grid.setColumnStretch(0, 5)
        grid.setColumnStretch(1, 4)

        # LEFT COLUMN: Step 1 (School) + Step 2 (Upload) + Step 3 (Optional Cover)
        left_col = QVBoxLayout()
        left_col.setSpacing(14)

        # Step 1 card
        step1_card = QFrame()
        step1_card.setObjectName("card")
        s1 = QVBoxLayout(step1_card)
        s1.setContentsMargins(18, 16, 18, 16)
        s1.setSpacing(10)

        self.step1_label = QLabel()
        self.step1_label.setObjectName("sectionLabel")
        s1.addWidget(self.step1_label)

        filter_row = QHBoxLayout()
        filter_row.setSpacing(8)
        self.school_search = QLineEdit()
        self.school_search.textChanged.connect(self._refresh_school_combo)
        self.region_combo = QComboBox()
        self.region_combo.setMinimumWidth(175)
        self.region_combo.currentIndexChanged.connect(self._refresh_school_combo)
        filter_row.addWidget(self.school_search, 1)
        filter_row.addWidget(self.region_combo)
        s1.addLayout(filter_row)

        self.school_combo = QComboBox()
        self.school_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.school_combo.setMinimumContentsLength(18)
        self.school_combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.school_combo.currentIndexChanged.connect(self._on_school_selected)
        s1.addWidget(self.school_combo)

        # Auto-applied preset card (read-only zero-config preview)
        preset_card = QFrame()
        preset_card.setObjectName("presetCard")
        pc = QVBoxLayout(preset_card)
        pc.setContentsMargins(14, 12, 14, 12)
        pc.setSpacing(8)

        pc_header = QHBoxLayout()
        self.preset_title = QLabel()
        self.preset_title.setStyleSheet("font-weight: 700; font-size: 12px;")
        self.preset_badge = QLabel()
        pc_header.addWidget(self.preset_title)
        pc_header.addStretch()
        pc_header.addWidget(self.preset_badge)
        pc.addLayout(pc_header)

        # Horizontal row: live school logo preview box (left) + preset metrics (right)
        pc_body = QHBoxLayout()
        pc_body.setSpacing(14)

        self.logo_preview_lbl = QLabel()
        self.logo_preview_lbl.setFixedSize(60, 60)
        self.logo_preview_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.logo_preview_lbl.setCursor(Qt.CursorShape.PointingHandCursor)
        self.logo_preview_lbl.setStyleSheet(
            "background-color: #FFFFFF; border: 1.5px dashed #94A3B8; border-radius: 10px; "
            "color: #94A3B8; font-size: 11px; font-weight: 600;"
        )
        self.logo_preview_lbl.mousePressEvent = lambda _e: self._pick_logo()
        pc_body.addWidget(self.logo_preview_lbl)

        metrics = QGridLayout()
        metrics.setHorizontalSpacing(14)
        metrics.setVerticalSpacing(6)
        self.m_margins_k = QLabel()
        self.m_margins_k.setObjectName("mutedLabel")
        self.m_margins_v = QLabel()
        self.m_margins_v.setObjectName("metricValue")
        self.m_font_k = QLabel()
        self.m_font_k.setObjectName("mutedLabel")
        self.m_font_v = QLabel()
        self.m_font_v.setObjectName("metricValue")
        self.m_spacing_k = QLabel()
        self.m_spacing_k.setObjectName("mutedLabel")
        self.m_spacing_v = QLabel()
        self.m_spacing_v.setObjectName("metricValue")
        self.m_pages_k = QLabel()
        self.m_pages_k.setObjectName("mutedLabel")
        self.m_pages_v = QLabel()
        self.m_pages_v.setObjectName("metricValue")

        for lbl in (self.m_margins_v, self.m_font_v, self.m_spacing_v, self.m_pages_v):
            lbl.setWordWrap(True)

        metrics.addWidget(self.m_margins_k, 0, 0)
        metrics.addWidget(self.m_margins_v, 1, 0)
        metrics.addWidget(self.m_font_k, 0, 1)
        metrics.addWidget(self.m_font_v, 1, 1)
        metrics.addWidget(self.m_spacing_k, 0, 2)
        metrics.addWidget(self.m_spacing_v, 1, 2)
        metrics.addWidget(self.m_pages_k, 0, 3)
        metrics.addWidget(self.m_pages_v, 1, 3)
        pc_body.addLayout(metrics, 1)
        pc.addLayout(pc_body)

        self.preset_note = QLabel()
        self.preset_note.setObjectName("mutedLabel")
        self.preset_note.setWordWrap(True)
        pc.addWidget(self.preset_note)

        s1.addWidget(preset_card)
        left_col.addWidget(step1_card)

        # Step 2 card
        step2_card = QFrame()
        step2_card.setObjectName("card")
        s2 = QVBoxLayout(step2_card)
        s2.setContentsMargins(18, 16, 18, 16)
        s2.setSpacing(10)

        self.step2_label = QLabel()
        self.step2_label.setObjectName("sectionLabel")
        s2.addWidget(self.step2_label)

        self.drop_zone = DropZone()
        self.drop_zone.file_dropped.connect(self._set_selected_file)
        self.drop_zone.clicked.connect(self._browse_file)
        s2.addWidget(self.drop_zone)

        btn_row = QHBoxLayout()
        self.btn_browse = QPushButton()
        self.btn_browse.setObjectName("secondaryBtn")
        self.btn_browse.clicked.connect(self._browse_file)

        self.btn_sample = QPushButton()
        self.btn_sample.setObjectName("secondaryBtn")
        self.btn_sample.clicked.connect(self._create_sample_file)

        self.btn_clear_file = QPushButton()
        self.btn_clear_file.setObjectName("secondaryBtn")
        self.btn_clear_file.clicked.connect(self._clear_selected_file)

        btn_row.addWidget(self.btn_browse)
        btn_row.addWidget(self.btn_sample)
        btn_row.addStretch()
        btn_row.addWidget(self.btn_clear_file)
        s2.addLayout(btn_row)

        left_col.addWidget(step2_card)

        # Step 3 card
        step3_card = QFrame()
        step3_card.setObjectName("card")
        s3 = QVBoxLayout(step3_card)
        s3.setContentsMargins(18, 16, 18, 16)
        s3.setSpacing(10)

        self.step3_label = QLabel()
        self.step3_label.setObjectName("sectionLabel")
        s3.addWidget(self.step3_label)

        form_grid = QGridLayout()
        form_grid.setSpacing(8)
        self.lbl_rtype = QLabel("Loại báo cáo")
        self.lbl_rtype.setObjectName("mutedLabel")
        self.in_rtype = QComboBox()
        self.lbl_rlang = QLabel("Ngôn ngữ báo cáo")
        self.lbl_rlang.setObjectName("mutedLabel")
        self.in_rlang = QComboBox()

        self.lbl_title = QLabel()
        self.lbl_title.setObjectName("mutedLabel")
        self.in_title = QLineEdit()
        self.lbl_author = QLabel()
        self.lbl_author.setObjectName("mutedLabel")
        self.in_author = QLineEdit()
        self.lbl_advisor = QLabel()
        self.lbl_advisor.setObjectName("mutedLabel")
        self.in_advisor = QLineEdit()
        self.lbl_city = QLabel("Thành phố (bìa)")
        self.lbl_city.setObjectName("mutedLabel")
        self.in_city = QLineEdit()
        self.in_city.setPlaceholderText("VD: Hà Nội / TP. Hồ Chí Minh")
        self.lbl_faculty = QLabel()
        self.lbl_faculty.setObjectName("mutedLabel")
        self.in_faculty = QLineEdit()

        form_grid.addWidget(self.lbl_rtype, 0, 0)
        form_grid.addWidget(self.lbl_rlang, 0, 1)
        form_grid.addWidget(self.in_rtype, 1, 0)
        form_grid.addWidget(self.in_rlang, 1, 1)
        s3.addLayout(form_grid)

        logo_row = QHBoxLayout()
        logo_row.setSpacing(8)
        self.lbl_logo = QLabel()
        self.lbl_logo.setObjectName("mutedLabel")
        self.btn_pick_logo = QPushButton()
        self.btn_pick_logo.setObjectName("secondaryBtn")
        self.btn_pick_logo.clicked.connect(self._pick_logo)
        self.btn_fetch_logo = QPushButton()
        self.btn_fetch_logo.setObjectName("secondaryBtn")
        self.btn_fetch_logo.clicked.connect(self._fetch_logo_auto)
        self.logo_name_lbl = QLabel()
        self.logo_name_lbl.setObjectName("mutedLabel")
        self.btn_clear_logo = QPushButton("✕")
        self.btn_clear_logo.setObjectName("secondaryBtn")
        self.btn_clear_logo.setFixedWidth(36)
        self.btn_clear_logo.clicked.connect(self._clear_logo)
        logo_row.addWidget(self.lbl_logo)
        logo_row.addWidget(self.btn_pick_logo)
        logo_row.addWidget(self.btn_fetch_logo)
        logo_row.addWidget(self.logo_name_lbl, 1)
        logo_row.addWidget(self.btn_clear_logo)
        s3.addLayout(logo_row)

        left_col.addWidget(step3_card)

        # RIGHT COLUMN: Options + 1-Click Action + Audit Summary
        right_col = QVBoxLayout()
        right_col.setSpacing(14)

        action_card = QFrame()
        action_card.setObjectName("card")
        ac = QVBoxLayout(action_card)
        ac.setContentsMargins(18, 16, 18, 16)
        ac.setSpacing(10)

        self.chk_cover = QCheckBox()
        self.chk_cover.setChecked(True)
        self.chk_clean = QCheckBox()
        self.chk_clean.setChecked(True)
        self.chk_headings = QCheckBox()
        self.chk_headings.setChecked(True)
        self.chk_toc = QCheckBox()
        self.chk_toc.setChecked(True)
        self.chk_pages = QCheckBox()
        self.chk_pages.setChecked(True)
        self.chk_renumber = QCheckBox()
        self.chk_renumber.setChecked(True)

        for chk in (self.chk_cover, self.chk_clean, self.chk_headings, self.chk_toc, self.chk_pages, self.chk_renumber):
            ac.addWidget(chk)

        ac.addSpacing(8)
        self.btn_process = QPushButton()
        self.btn_process.setObjectName("primaryBtn")
        self.btn_process.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_process.clicked.connect(self._run_single_format)
        ac.addWidget(self.btn_process)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        ac.addWidget(self.progress)

        self.status_label = QLabel()
        self.status_label.setObjectName("mutedLabel")
        self.status_label.setWordWrap(True)
        ac.addWidget(self.status_label)

        open_row = QHBoxLayout()
        self.btn_open_file = QPushButton()
        self.btn_open_file.setObjectName("successBtn")
        self.btn_open_file.setEnabled(False)
        self.btn_open_file.clicked.connect(self._open_last_file)

        self.btn_open_folder = QPushButton()
        self.btn_open_folder.setObjectName("secondaryBtn")
        self.btn_open_folder.setEnabled(False)
        self.btn_open_folder.clicked.connect(self._open_last_folder)

        open_row.addWidget(self.btn_open_file)
        open_row.addWidget(self.btn_open_folder)
        ac.addLayout(open_row)

        right_col.addWidget(action_card)

        summary_card = QFrame()
        summary_card.setObjectName("card")
        sc = QVBoxLayout(summary_card)
        sc.setContentsMargins(18, 16, 18, 16)
        sc.setSpacing(8)

        self.summary_title = QLabel()
        self.summary_title.setObjectName("sectionLabel")
        sc.addWidget(self.summary_title)

        self.summary_body = QLabel()
        self.summary_body.setObjectName("mutedLabel")
        self.summary_body.setWordWrap(True)
        self.summary_body.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        sc.addWidget(self.summary_body, 1)

        right_col.addWidget(summary_card, 1)

        grid.addLayout(left_col, 0, 0)
        grid.addLayout(right_col, 0, 1)
        layout.addLayout(grid, 1)

        scroll.setWidget(container)
        return scroll

    def _build_cover_setup_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 20, 28, 20)
        layout.setSpacing(12)

        title = QLabel("Setting up trang bìa")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        split = QHBoxLayout()
        split.setSpacing(18)

        # Left column: all cover controls & inputs
        card = QFrame()
        card.setObjectName("card")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(18, 16, 18, 16)
        c_lay.setSpacing(10)

        lbl = QLabel("Mẫu bìa Word có sẵn (.docx)")
        lbl.setObjectName("sectionLabel")
        c_lay.addWidget(lbl)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        self.btn_pick_custom_cover = QPushButton("Chọn file bìa (.docx)...")
        self.btn_pick_custom_cover.setObjectName("primaryBtn")
        self.btn_pick_custom_cover.clicked.connect(self._pick_custom_cover)
        self.btn_clear_custom_cover = QPushButton("Dùng bìa tự động")
        self.btn_clear_custom_cover.setObjectName("secondaryBtn")
        self.btn_clear_custom_cover.clicked.connect(self._clear_custom_cover)
        btn_row.addWidget(self.btn_pick_custom_cover)
        btn_row.addWidget(self.btn_clear_custom_cover)
        c_lay.addLayout(btn_row)

        self.lbl_custom_cover_status = QLabel("Đang dùng: Bìa tự động theo chuẩn trường")
        self.lbl_custom_cover_status.setObjectName("mutedLabel")
        c_lay.addWidget(self.lbl_custom_cover_status)

        border_lbl = QLabel("Viền trang bìa có sẵn trong Word")
        border_lbl.setObjectName("sectionLabel")
        c_lay.addWidget(border_lbl)

        self.in_cover_style = QComboBox()
        self.in_cover_style.addItem("Khung đôi (Double)", "double_frame")
        self.in_cover_style.addItem("Khung đơn (Single)", "single_frame")
        self.in_cover_style.addItem("Đậm ngoài mảnh trong (Thick-Thin)", "thick_thin")
        self.in_cover_style.addItem("Khung ba nét (Triple)", "triple")
        self.in_cover_style.addItem("Viền lượn sóng (Wave)", "wave")
        self.in_cover_style.addItem("Viền nổi 3D (3D Emboss)", "threeDEmboss")
        self.in_cover_style.addItem("Không khung", "no_frame")
        c_lay.addWidget(self.in_cover_style)

        color_row = QHBoxLayout()
        color_row.setSpacing(8)
        color_lbl = QLabel("Màu viền (Hex):")
        color_lbl.setObjectName("mutedLabel")
        self.in_border_color = QLineEdit("#1F3A5F")
        self.in_border_color.setMaxLength(7)
        self.in_border_color.setFixedWidth(96)
        self.btn_pick_border_color = QPushButton("Bảng màu...")
        self.btn_pick_border_color.setObjectName("secondaryBtn")
        self.btn_pick_border_color.clicked.connect(self._pick_border_color)
        color_row.addWidget(color_lbl)
        color_row.addWidget(self.in_border_color)
        color_row.addWidget(self.btn_pick_border_color)
        color_row.addStretch()
        c_lay.addLayout(color_row)

        info_grid = QGridLayout()
        info_grid.setSpacing(8)
        info_grid.addWidget(self.lbl_title, 0, 0)
        info_grid.addWidget(self.lbl_faculty, 0, 1)
        info_grid.addWidget(self.in_title, 1, 0)
        info_grid.addWidget(self.in_faculty, 1, 1)
        info_grid.addWidget(self.lbl_author, 2, 0)
        info_grid.addWidget(self.lbl_advisor, 2, 1)
        info_grid.addWidget(self.in_author, 3, 0)
        info_grid.addWidget(self.in_advisor, 3, 1)
        info_grid.addWidget(self.lbl_city, 4, 0)
        info_grid.addWidget(self.in_city, 5, 0, 1, 2)
        c_lay.addLayout(info_grid)
        c_lay.addStretch()

        split.addWidget(card, 1)

        # Right column: Full-height A4 Cover Preview
        self.cover_preview_box = QFrame()
        self.cover_preview_box.setFixedWidth(420)
        self.cover_preview_box.setMinimumHeight(580)
        cp_layout = QVBoxLayout(self.cover_preview_box)
        cp_layout.setContentsMargins(28, 30, 28, 24)
        cp_layout.setSpacing(10)
        self.cp_school = QLabel()
        self.cp_school.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cp_school.setWordWrap(True)
        self.cp_school.setStyleSheet("font-weight: 700; font-size: 12px; color: #111827;")
        self.cp_logo = QLabel()
        self.cp_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cp_logo.setFixedHeight(64)
        self.cp_rtype = QLabel()
        self.cp_rtype.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cp_rtype.setStyleSheet("font-weight: 700; font-size: 14px; color: #111827;")
        self.cp_title = QLabel()
        self.cp_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cp_title.setWordWrap(True)
        self.cp_title.setStyleSheet("font-weight: 800; font-size: 17px; color: #000000;")
        self.cp_meta = QLabel()
        self.cp_meta.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cp_meta.setWordWrap(True)
        self.cp_meta.setStyleSheet("font-size: 12px; color: #374151;")
        self.cp_footer = QLabel()
        self.cp_footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cp_footer.setStyleSheet("font-weight: 700; font-size: 12px; color: #000000;")
        cp_layout.addWidget(self.cp_school)
        cp_layout.addWidget(self.cp_logo)
        cp_layout.addWidget(self.cp_rtype)
        cp_layout.addWidget(self.cp_title)
        cp_layout.addStretch()
        cp_layout.addWidget(self.cp_meta)
        cp_layout.addSpacing(12)
        cp_layout.addWidget(self.cp_footer)

        split.addWidget(self.cover_preview_box, 0)
        layout.addLayout(split, 1)

        for w in (self.in_title, self.in_author, self.in_advisor, self.in_faculty, self.in_city, self.in_border_color):
            w.textChanged.connect(self._update_cover_preview)
        for cb in (self.in_rtype, self.in_rlang, self.in_cover_style, self.school_combo):
            cb.currentIndexChanged.connect(self._update_cover_preview)
        self._update_cover_preview()
        return page

    def _pick_border_color(self) -> None:
        current = self.in_border_color.text().strip() or "#1F3A5F"
        color = QColorDialog.getColor(current, self, "Chọn màu viền trang bìa")
        if color.isValid():
            self.in_border_color.setText(color.name().upper())

    def _pick_custom_cover(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Chọn file bìa Word (.docx)", "", "Word Document (*.docx)"
        )
        if path:
            self.custom_cover_path = Path(path)
            self.lbl_custom_cover_status.setText(f"Đang dùng bìa Word: {self.custom_cover_path.name}")

    def _clear_custom_cover(self) -> None:
        self.custom_cover_path = None
        self.lbl_custom_cover_status.setText("Đang dùng: Bìa tự động theo chuẩn trường")

    def _build_library_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(14)

        self.lib_title = QLabel()
        self.lib_title.setObjectName("pageTitle")
        self.lib_subtitle = QLabel()
        self.lib_subtitle.setObjectName("pageSubtitle")
        self.lib_stats = QLabel()
        self.lib_stats.setObjectName("badgeStandard")
        layout.addWidget(self.lib_title)
        layout.addWidget(self.lib_subtitle)
        layout.addWidget(self.lib_stats)

        lib_filter_row = QHBoxLayout()
        lib_filter_row.setSpacing(8)
        self.lib_search = QLineEdit()
        self.lib_search.textChanged.connect(self._populate_library_table)
        self.lib_region_combo = QComboBox()
        self.lib_region_combo.setMinimumWidth(190)
        self.lib_region_combo.currentIndexChanged.connect(self._populate_library_table)
        lib_filter_row.addWidget(self.lib_search, 1)
        lib_filter_row.addWidget(self.lib_region_combo)
        layout.addLayout(lib_filter_row)

        self.lib_table = QTableWidget()
        self.lib_table.setColumnCount(7)
        self.lib_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.lib_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.lib_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.lib_table.verticalHeader().setVisible(False)
        self.lib_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.lib_table.setColumnWidth(0, 92)
        self.lib_table.setColumnWidth(2, 130)
        self.lib_table.setColumnWidth(3, 120)
        self.lib_table.setColumnWidth(4, 155)
        self.lib_table.setColumnWidth(5, 86)
        self.lib_table.setColumnWidth(6, 135)
        self.lib_table.cellDoubleClicked.connect(self._pick_school_from_library)
        layout.addWidget(self.lib_table, 1)
        return page

    def _build_batch_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(14)

        self.batch_title = QLabel()
        self.batch_title.setObjectName("pageTitle")
        self.batch_subtitle = QLabel()
        self.batch_subtitle.setObjectName("pageSubtitle")
        layout.addWidget(self.batch_title)
        layout.addWidget(self.batch_subtitle)

        card = QFrame()
        card.setObjectName("card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(18, 16, 18, 16)
        cl.setSpacing(10)

        top = QHBoxLayout()
        self.btn_batch_add = QPushButton()
        self.btn_batch_add.setObjectName("secondaryBtn")
        self.btn_batch_add.clicked.connect(self._add_batch_files)
        self.btn_batch_clear = QPushButton()
        self.btn_batch_clear.setObjectName("secondaryBtn")
        self.btn_batch_clear.clicked.connect(self._clear_batch_files)
        self.btn_batch_run = QPushButton()
        self.btn_batch_run.setObjectName("primaryBtn")
        self.btn_batch_run.clicked.connect(self._run_batch_format)
        top.addWidget(self.btn_batch_add)
        top.addWidget(self.btn_batch_clear)
        top.addStretch()
        top.addWidget(self.btn_batch_run)
        cl.addLayout(top)

        self.batch_list = QListWidget()
        cl.addWidget(self.batch_list, 1)

        self.batch_progress = QProgressBar()
        self.batch_progress.setValue(0)
        self.batch_progress.setTextVisible(False)
        cl.addWidget(self.batch_progress)

        self.batch_status = QLabel()
        self.batch_status.setObjectName("mutedLabel")
        cl.addWidget(self.batch_status)

        layout.addWidget(card, 1)
        return page

    def _build_settings_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(14)

        self.settings_title = QLabel()
        self.settings_title.setObjectName("pageTitle")
        layout.addWidget(self.settings_title)

        card = QFrame()
        card.setObjectName("card")
        fl = QGridLayout(card)
        fl.setContentsMargins(22, 20, 22, 20)
        fl.setSpacing(14)

        self.set_lang_lbl = QLabel()
        self.set_lang_lbl.setObjectName("sectionLabel")
        self.set_lang_combo = QComboBox()
        for code, label in LANGUAGES.items():
            self.set_lang_combo.addItem(label, code)
        self.set_lang_combo.currentIndexChanged.connect(self._on_settings_lang_changed)

        self.set_theme_lbl = QLabel()
        self.set_theme_lbl.setObjectName("sectionLabel")
        self.set_theme_btn = QPushButton()
        self.set_theme_btn.setObjectName("secondaryBtn")
        self.set_theme_btn.clicked.connect(self._toggle_theme)

        self.set_out_lbl = QLabel()
        self.set_out_lbl.setObjectName("sectionLabel")
        self.set_out_val = QLabel()
        self.set_out_val.setObjectName("mutedLabel")
        self.set_out_btn = QPushButton("...")
        self.set_out_btn.setObjectName("secondaryBtn")
        self.set_out_btn.setFixedWidth(54)
        self.set_out_btn.clicked.connect(self._choose_output_dir)

        fl.addWidget(self.set_lang_lbl, 0, 0)
        fl.addWidget(self.set_lang_combo, 0, 1)
        fl.addWidget(self.set_theme_lbl, 1, 0)
        fl.addWidget(self.set_theme_btn, 1, 1)
        fl.addWidget(self.set_out_lbl, 2, 0)
        out_row = QHBoxLayout()
        out_row.addWidget(self.set_out_val, 1)
        out_row.addWidget(self.set_out_btn)
        fl.addLayout(out_row, 2, 1)
        layout.addWidget(card)

        ticket_card = QFrame()
        ticket_card.setObjectName("card")
        tl = QVBoxLayout(ticket_card)
        tl.setContentsMargins(22, 18, 22, 18)
        tl.setSpacing(10)
        tl_title = QLabel("Tạo Ticket hỗ trợ / Báo lỗi")
        tl_title.setObjectName("sectionLabel")
        self.ticket_subject = QLineEdit()
        self.ticket_subject.setPlaceholderText("Tiêu đề ticket (VD: Lỗi định dạng bảng / Yêu cầu thêm trường...)")
        self.ticket_body = QTextEdit()
        self.ticket_body.setPlaceholderText("Mô tả chi tiết vấn đề hoặc góp ý của bạn...")
        self.ticket_body.setFixedHeight(76)
        t_btns = QHBoxLayout()
        t_btns.setSpacing(10)
        btn_mail = QPushButton("Gửi qua Email")
        btn_mail.setObjectName("secondaryBtn")
        btn_mail.clicked.connect(self._send_ticket_email)
        btn_web = QPushButton("Tạo Ticket trên Web (GitHub)")
        btn_web.setObjectName("primaryBtn")
        btn_web.clicked.connect(self._send_ticket_web)
        t_btns.addWidget(btn_mail)
        t_btns.addWidget(btn_web)
        t_btns.addStretch()
        tl.addWidget(tl_title)
        tl.addWidget(self.ticket_subject)
        tl.addWidget(self.ticket_body)
        tl.addLayout(t_btns)
        layout.addWidget(ticket_card)

        about_card = QFrame()
        about_card.setObjectName("card")
        al = QVBoxLayout(about_card)
        al.setContentsMargins(22, 18, 22, 18)
        al.setSpacing(8)
        self.about_title = QLabel()
        self.about_title.setObjectName("sectionLabel")
        self.about_text = QLabel()
        self.about_text.setObjectName("mutedLabel")
        self.about_text.setWordWrap(True)
        al.addWidget(self.about_title)
        al.addWidget(self.about_text)
        layout.addWidget(about_card)
        layout.addStretch()
        return page

    def _send_ticket_email(self) -> None:
        from urllib.parse import quote
        subj = quote(self.ticket_subject.text().strip() or "[DocuQuicker] Hỗ trợ / Báo lỗi")
        body = quote(self.ticket_body.toPlainText().strip() or "")
        QDesktopServices.openUrl(QUrl(f"mailto:ducmanh.dntp@gmail.com?subject={subj}&body={body}"))

    def _send_ticket_web(self) -> None:
        from urllib.parse import quote
        title = quote(self.ticket_subject.text().strip() or "Hỗ trợ / Báo lỗi DocuQuicker")
        body = quote(self.ticket_body.toPlainText().strip() or "")
        QDesktopServices.openUrl(
            QUrl(f"https://github.com/draculerpain/DocuQuicker/issues/new?title={title}&body={body}")
        )

    # ---- THEME & I18N ----
    def _apply_theme(self) -> None:
        self.setStyleSheet(DARK_QSS if self.dark_mode else LIGHT_QSS)
        self._update_theme_labels()

    def _toggle_theme(self) -> None:
        self.dark_mode = not self.dark_mode
        self._apply_theme()

    def _update_theme_labels(self) -> None:
        t = self.tr_mgr.t
        label = f"☀  {t('theme_light')}" if self.dark_mode else f"🌙  {t('theme_dark')}"
        self.theme_btn.setText(label)
        self.set_theme_btn.setText(label)

    def _on_language_changed(self, idx: int) -> None:
        code = self.lang_combo.itemData(idx)
        if not code:
            return
        self.tr_mgr.lang = code
        self.set_lang_combo.blockSignals(True)
        self.set_lang_combo.setCurrentIndex(idx)
        self.set_lang_combo.blockSignals(False)
        self._retranslate_ui()

    def _on_settings_lang_changed(self, idx: int) -> None:
        self.lang_combo.setCurrentIndex(idx)

    def _retranslate_ui(self) -> None:
        t = self.tr_mgr.t
        self.schools_badge.setText(t("schools_count", count=len(self.universities)))

        nav_labels = [
            f"✨  {t('nav_format')}",
            "🎨  Setting up trang bìa",
            f"🏛  {t('nav_universities')}",
            f"📚  {t('nav_batch')}",
            f"⚙  {t('nav_settings')}",
        ]
        for btn, label in zip(self.nav_buttons, nav_labels):
            btn.setText(label)

        self.sb_lang_caption.setText(t("settings_lang"))
        self._update_theme_labels()

        # Format page
        self.hero_title.setText(t("hero_title"))
        self.hero_desc.setText(t("hero_desc"))
        self.step1_label.setText(t("step_1_label"))
        self.school_search.setPlaceholderText(t("search_school_placeholder"))

        cur_region = self.region_combo.currentData() or "all"
        self.region_combo.blockSignals(True)
        self.region_combo.clear()
        for r_code, r_key in [
            ("all", "all_regions"),
            ("north", "region_north"),
            ("central", "region_central"),
            ("south", "region_south"),
            ("national", "region_national"),
        ]:
            self.region_combo.addItem(t(r_key), r_code)
        r_idx = self.region_combo.findData(cur_region)
        if r_idx >= 0:
            self.region_combo.setCurrentIndex(r_idx)
        self.region_combo.blockSignals(False)

        self.preset_title.setText(t("preset_card_title"))
        self.m_margins_k.setText(t("preset_margins"))
        self.m_font_k.setText(t("preset_font"))
        self.m_spacing_k.setText(t("preset_spacing"))
        self.m_pages_k.setText(t("preset_pages"))

        self.step2_label.setText(t("step_2_label"))
        if self.selected_file:
            self.drop_zone.title_label.setText(f"{t('drop_selected')} {self.selected_file.name}")
            self.drop_zone.subtitle_label.setText(str(self.selected_file))
        else:
            self.drop_zone.title_label.setText(t("drop_title"))
            self.drop_zone.subtitle_label.setText(t("drop_subtitle"))

        self.btn_browse.setText(t("btn_browse"))
        self.btn_sample.setText(t("btn_create_sample"))
        self.btn_clear_file.setText(t("btn_clear"))

        self.step3_label.setText(t("step_3_label"))
        self.lbl_rtype.setText(t("field_report_type"))
        self.lbl_rlang.setText(t("field_report_lang"))

        cur_rtype = self.in_rtype.currentData() or "thesis"
        self.in_rtype.blockSignals(True)
        self.in_rtype.clear()
        for k in ("thesis", "capstone", "internship", "report"):
            self.in_rtype.addItem(t(f"rtype_{k}"), k)
        rt_idx = self.in_rtype.findData(cur_rtype)
        if rt_idx >= 0:
            self.in_rtype.setCurrentIndex(rt_idx)
        self.in_rtype.blockSignals(False)

        cur_rlang = self.in_rlang.currentData() or "vi"
        self.in_rlang.blockSignals(True)
        self.in_rlang.clear()
        self.in_rlang.addItem(t("rlang_vi"), "vi")
        self.in_rlang.addItem(t("rlang_en"), "en")
        rl_idx = self.in_rlang.findData(cur_rlang)
        if rl_idx >= 0:
            self.in_rlang.setCurrentIndex(rl_idx)
        self.in_rlang.blockSignals(False)

        self.lbl_title.setText(t("field_title"))
        self.in_title.setPlaceholderText(t("field_title_ph"))
        self.lbl_author.setText(t("field_author"))
        self.in_author.setPlaceholderText(t("field_author_ph"))
        self.lbl_advisor.setText(t("field_advisor"))
        self.in_advisor.setPlaceholderText(t("field_advisor_ph"))
        self.lbl_faculty.setText(t("field_faculty"))
        self.in_faculty.setPlaceholderText(t("field_faculty_ph"))
        self.lbl_logo.setText(t("field_logo"))
        self.btn_pick_logo.setText(t("btn_pick_logo"))
        self.btn_fetch_logo.setText(f"⬇ {t('btn_fetch_logo')}")
        self.logo_name_lbl.setText(self.selected_logo.name if self.selected_logo else t("logo_none"))

        self.chk_cover.setText(t("opt_cover"))
        self.chk_clean.setText(t("opt_clean"))
        self.chk_headings.setText(t("opt_headings"))
        self.chk_toc.setText(t("opt_toc_placeholder"))
        self.chk_pages.setText(t("opt_page_numbers"))
        self.chk_renumber.setText(t("opt_renumber"))

        self.btn_process.setText(f"⚡  {t('btn_process')}")
        self.btn_open_file.setText(t("btn_open_file"))
        self.btn_open_folder.setText(t("btn_open_folder"))
        self.status_label.setText(t("status_ready"))
        self.summary_title.setText(t("summary_title"))
        if not self.last_output_path:
            self.summary_body.setText(t("summary_empty"))

        # Library page
        self.lib_title.setText(t("lib_title"))
        self.lib_subtitle.setText(t("lib_subtitle"))
        counts = {"north": 0, "central": 0, "south": 0, "national": 0}
        for u in self.universities:
            if u.region in counts:
                counts[u.region] += 1
        self.lib_stats.setText(
            t("lib_stats", total=len(self.universities), **counts)
        )
        cur_lib_region = self.lib_region_combo.currentData() or "all"
        self.lib_region_combo.blockSignals(True)
        self.lib_region_combo.clear()
        for r_code, r_key in [
            ("all", "all_regions"),
            ("north", "region_north"),
            ("central", "region_central"),
            ("south", "region_south"),
            ("national", "region_national"),
        ]:
            self.lib_region_combo.addItem(t(r_key), r_code)
        lr_idx = self.lib_region_combo.findData(cur_lib_region)
        if lr_idx >= 0:
            self.lib_region_combo.setCurrentIndex(lr_idx)
        self.lib_region_combo.blockSignals(False)

        self.lib_search.setPlaceholderText(t("search_school_placeholder"))
        self.lib_table.setHorizontalHeaderLabels([
            t("col_code"),
            t("col_name"),
            t("col_region"),
            t("col_margins"),
            t("col_font"),
            t("col_spacing"),
            t("col_source"),
        ])
        self._populate_library_table()

        # Batch page
        self.batch_title.setText(t("batch_title"))
        self.batch_subtitle.setText(t("batch_subtitle"))
        self.btn_batch_add.setText(t("btn_add_files"))
        self.btn_batch_clear.setText(t("btn_clear"))
        self.btn_batch_run.setText(t("btn_batch_run"))
        if not self.batch_files:
            self.batch_status.setText(t("batch_empty"))

        # Settings page
        self.settings_title.setText(t("settings_title"))
        self.set_lang_lbl.setText(t("settings_lang"))
        self.set_theme_lbl.setText(t("settings_theme"))
        self.set_out_lbl.setText(t("settings_output_dir"))
        self.set_out_val.setText(str(self.default_output_dir) if self.default_output_dir else t("settings_output_same"))
        self.about_title.setText(t("settings_about"))
        self.about_text.setText(t("settings_about_text"))

        self._update_preset_card()

    # ---- ACTIONS ----
    def _switch_page(self, idx: int) -> None:
        self.stack.setCurrentIndex(idx)

    def _refresh_school_combo(self) -> None:
        q = self.school_search.text()
        region = self.region_combo.currentData() or "all"
        prev_id = self.selected_preset.id if self.selected_preset else None
        self.filtered_universities = filter_universities(self.universities, query=q, region=region)

        self.school_combo.blockSignals(True)
        self.school_combo.clear()
        for uni in self.filtered_universities:
            self.school_combo.addItem(f"{uni.code} — {uni.name_vi} ({uni.city})", uni.id)

        if prev_id:
            idx = self.school_combo.findData(prev_id)
            if idx >= 0:
                self.school_combo.setCurrentIndex(idx)
            elif self.school_combo.count() > 0:
                self.school_combo.setCurrentIndex(0)
        elif self.school_combo.count() > 0:
            self.school_combo.setCurrentIndex(0)
        self.school_combo.blockSignals(False)
        self._on_school_selected(self.school_combo.currentIndex())

    def _update_logo_preview(self) -> None:
        if not hasattr(self, "logo_preview_lbl"):
            return
        if self.selected_logo and self.selected_logo.is_file():
            pix = QPixmap(str(self.selected_logo))
            if not pix.isNull():
                scaled = pix.scaled(
                    60,
                    60,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                self.logo_preview_lbl.setPixmap(scaled)
                self.logo_preview_lbl.setText("")
                self.logo_preview_lbl.setStyleSheet(
                    "background-color: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 10px; padding: 3px;"
                )
                return
        self.logo_preview_lbl.setPixmap(QPixmap())
        self.logo_preview_lbl.setText("+ Logo")
        self.logo_preview_lbl.setStyleSheet(
            "background-color: transparent; border: 1.5px dashed #94A3B8; border-radius: 10px; "
            "color: #94A3B8; font-size: 11px; font-weight: 600;"
        )

    def _on_school_selected(self, idx: int) -> None:
        if 0 <= idx < len(self.filtered_universities):
            self.selected_preset = self.filtered_universities[idx]
            cached_logo = find_local_logo(self.selected_preset.code)
            if cached_logo:
                self.selected_logo = cached_logo
                if hasattr(self, "logo_name_lbl"):
                    self.logo_name_lbl.setText(f"{cached_logo.name} (auto)")
            else:
                self.selected_logo = None
                if hasattr(self, "logo_name_lbl"):
                    self.logo_name_lbl.setText(self.tr_mgr.t("logo_none"))
            self._update_logo_preview()
        self._update_preset_card()

    def _update_preset_card(self) -> None:
        uni = self.selected_preset
        if not uni:
            return
        t = self.tr_mgr.t
        m = uni.margins_cm
        self.m_margins_v.setText(f"{m['left']}/{m['right']}/{m['top']}/{m['bottom']} cm")
        self.m_font_v.setText(f"{uni.font_name} {uni.body_size_pt:g}pt")
        self.m_spacing_v.setText(f"{uni.line_spacing:g} lines")
        self.m_pages_v.setText(t(f"page_num_{uni.page_number_pos}"))

        is_verified = uni.source_type == "verified"
        self.preset_badge.setObjectName("badgeVerified" if is_verified else "badgeStandard")
        self.preset_badge.setText(t("preset_badge_verified" if is_verified else "preset_badge_standard"))
        self.preset_badge.style().unpolish(self.preset_badge)
        self.preset_badge.style().polish(self.preset_badge)

        note_text = uni.note_vi if self.tr_mgr.lang == "vi" else uni.note_en
        self.preset_note.setText(f"{t('preset_note_label')}: {note_text}")

    def _populate_library_table(self) -> None:
        t = self.tr_mgr.t
        q = self.lib_search.text() if hasattr(self, "lib_search") else ""
        region = self.lib_region_combo.currentData() or "all" if hasattr(self, "lib_region_combo") else "all"
        items = filter_universities(self.universities, query=q, region=region)
        self.lib_table.setRowCount(len(items))
        region_map = {
            "north": t("region_north"),
            "central": t("region_central"),
            "south": t("region_south"),
            "national": t("region_national"),
        }
        for row, uni in enumerate(items):
            m = uni.margins_cm
            vals = [
                uni.code,
                uni.name_vi,
                region_map.get(uni.region, uni.region),
                f"{m['left']}/{m['right']}/{m['top']}/{m['bottom']}",
                f"{uni.font_name} {uni.body_size_pt:g}pt",
                f"{uni.line_spacing:g}",
                t("preset_badge_verified" if uni.source_type == "verified" else "preset_badge_standard"),
            ]
            for col, val in enumerate(vals):
                cell = QTableWidgetItem(val)
                cell.setData(Qt.ItemDataRole.UserRole, uni.id)
                self.lib_table.setItem(row, col, cell)

    def _pick_school_from_library(self, row: int, _col: int) -> None:
        item = self.lib_table.item(row, 0)
        if not item:
            return
        uni_id = item.data(Qt.ItemDataRole.UserRole)
        target = next((u for u in self.universities if u.id == uni_id), None)
        if target:
            self.selected_preset = target
            self.school_search.clear()
            self.region_combo.setCurrentIndex(0)
            idx = self.school_combo.findData(target.id)
            if idx >= 0:
                self.school_combo.setCurrentIndex(idx)
            self.nav_buttons[0].setChecked(True)
            self._switch_page(0)

    def _browse_file(self) -> None:
        path_str, _ = QFileDialog.getOpenFileName(
            self,
            self.tr_mgr.t("btn_browse"),
            "",
            "Report files (*.docx *.txt *.md);;All files (*.*)",
        )
        if path_str:
            self._set_selected_file(Path(path_str))

    def _set_selected_file(self, path: Path) -> None:
        self.selected_file = path
        self.drop_zone.icon_label.setText("✅")
        self.drop_zone.title_label.setText(f"{self.tr_mgr.t('drop_selected')} {path.name}")
        self.drop_zone.subtitle_label.setText(str(path))
        if not self.in_title.text().strip():
            self.in_title.setText(path.stem.replace("_", " ").replace("-", " "))

    def _clear_selected_file(self) -> None:
        self.selected_file = None
        self.drop_zone.icon_label.setText("📄")
        self.drop_zone.title_label.setText(self.tr_mgr.t("drop_title"))
        self.drop_zone.subtitle_label.setText(self.tr_mgr.t("drop_subtitle"))

    def _create_sample_file(self) -> None:
        target = Path.cwd() / "samples" / "bao_cao_tho_mau.docx"
        created = create_sample_raw_report(target)
        self._set_selected_file(created)
        self.in_title.setText("Xây dựng hệ thống chuẩn hóa báo cáo học thuật tự động")
        self.status_label.setText(f"{self.tr_mgr.t('msg_sample_created')} {created.name}")

    def _pick_logo(self) -> None:
        path_str, _ = QFileDialog.getOpenFileName(
            self,
            self.tr_mgr.t("btn_pick_logo"),
            "",
            "Images (*.png *.jpg *.jpeg);;All files (*.*)",
        )
        if path_str:
            src = Path(path_str)
            if self.selected_preset:
                try:
                    self.selected_logo = save_logo_to_cache(self.selected_preset.code, src)
                except Exception:
                    self.selected_logo = src
            else:
                self.selected_logo = src
            self.logo_name_lbl.setText(self.selected_logo.name)
            self._update_logo_preview()

    def _fetch_logo_auto(self) -> None:
        if not self.selected_preset:
            return
        self.btn_fetch_logo.setEnabled(False)
        self.logo_name_lbl.setText(self.tr_mgr.t("logo_fetching"))
        self._logo_worker = LogoFetchWorker(self.selected_preset)
        self._logo_worker.done.connect(self._on_logo_fetched)
        self._logo_worker.start()

    def _on_logo_fetched(self, result: object) -> None:
        self.btn_fetch_logo.setEnabled(True)
        if isinstance(result, Path) and result.is_file():
            self.selected_logo = result
            self.logo_name_lbl.setText(f"{result.name} (auto)")
        else:
            self.logo_name_lbl.setText(self.tr_mgr.t("logo_fetch_failed"))
        self._update_logo_preview()

    def _clear_logo(self) -> None:
        self.selected_logo = None
        self.logo_name_lbl.setText(self.tr_mgr.t("logo_none"))
        self._update_logo_preview()

    def _update_cover_preview(self) -> None:
        if not hasattr(self, "cover_preview_box"):
            return
        style = self.in_cover_style.currentData() or "double_frame"
        hex_col = self.in_border_color.text().strip() if hasattr(self, "in_border_color") else "#1F3A5F"
        if not hex_col.startswith("#") or len(hex_col) != 7:
            hex_col = "#1F3A5F"
        if style == "no_frame":
            border_css = "border: 1px dashed #cbd5e1;"
        elif style == "single_frame":
            border_css = f"border: 2px solid {hex_col};"
        else:
            border_css = f"border: 4px double {hex_col};"
        self.cover_preview_box.setStyleSheet(
            f"background: #ffffff; border-radius: 6px; {border_css}"
        )
        preset = self._current_university() if hasattr(self, "_current_university") else None
        school_name = preset.name_vi.upper() if preset else (self.school_combo.currentText().upper() or "TRƯỜNG ĐẠI HỌC")
        if self.in_faculty.text().strip():
            school_name += f"\n{self.in_faculty.text().strip().upper()}"
        self.cp_school.setText(school_name)

        if self.selected_logo and Path(self.selected_logo).is_file():
            pix = QPixmap(str(self.selected_logo)).scaled(
                40, 40, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
            self.cp_logo.setPixmap(pix)
            self.cp_logo.setVisible(True)
        else:
            self.cp_logo.clear()
            self.cp_logo.setVisible(False)

        self.cp_rtype.setText(self.in_rtype.currentText().upper() or "BÁO CÁO HỌC THUẬT")
        self.cp_title.setText((self.in_title.text().strip() or "TÊN ĐỀ TÀI BÁO CÁO").upper())
        author = self.in_author.text().strip() or "Sinh viên thực hiện"
        advisor = self.in_advisor.text().strip() or "Giảng viên hướng dẫn"
        self.cp_meta.setText(f"SVTH: {author}\nGVHD: {advisor}")
        city_txt = self.in_city.text().strip() if hasattr(self, "in_city") else ""
        if not city_txt and preset:
            city_txt = preset.city
        self.cp_footer.setText(f"{city_txt or 'Hà Nội'}, năm 2026")

    def _gather_cover(self) -> CoverInfo:
        return CoverInfo(
            title=self.in_title.text().strip(),
            author=self.in_author.text().strip(),
            advisor=self.in_advisor.text().strip(),
            faculty=self.in_faculty.text().strip(),
            report_kind=self.in_rtype.currentData() or "thesis",
            report_lang=self.in_rlang.currentData() or "vi",
            logo_path=str(self.selected_logo) if self.selected_logo else None,
            cover_style=self.in_cover_style.currentData() or "double_frame",
            cover_border_color=(self.in_border_color.text().strip().lstrip("#") or "1F3A5F") if hasattr(self, "in_border_color") else "1F3A5F",
            custom_cover_path=str(getattr(self, "custom_cover_path", None)) if getattr(self, "custom_cover_path", None) else None,
            city=self.in_city.text().strip(),
        )

    def _gather_options(self) -> ProcessOptions:
        return ProcessOptions(
            generate_cover=self.chk_cover.isChecked(),
            clean_text=self.chk_clean.isChecked(),
            detect_headings=self.chk_headings.isChecked(),
            insert_toc=self.chk_toc.isChecked(),
            add_page_numbers=self.chk_pages.isChecked(),
            auto_renumber_captions=self.chk_renumber.isChecked(),
        )

    def _run_single_format(self) -> None:
        t = self.tr_mgr.t
        if not self.selected_preset:
            QMessageBox.warning(self, __app_name__, t("msg_no_school"))
            return
        if not self.selected_file or not self.selected_file.is_file():
            QMessageBox.warning(self, __app_name__, t("msg_no_file"))
            return

        self.btn_process.setEnabled(False)
        self.progress.setRange(0, 0)
        self.status_label.setText(t("status_processing"))

        self._worker = FormatWorker(
            files=[self.selected_file],
            preset=self.selected_preset,
            output_dir=self.default_output_dir,
            cover=self._gather_cover(),
            options=self._gather_options(),
        )
        self._worker.finished_one.connect(self._on_single_done)
        self._worker.failed.connect(self._on_format_error)
        self._worker.all_done.connect(lambda _: self.btn_process.setEnabled(True))
        self._worker.start()

    def _on_single_done(self, res: ProcessResult) -> None:
        t = self.tr_mgr.t
        self.last_output_path = res.output_path
        self.progress.setRange(0, 100)
        self.progress.setValue(100)
        self.status_label.setText(f"✅ {t('status_done')}")
        self.btn_open_file.setEnabled(True)
        self.btn_open_folder.setEnabled(True)

        lines = [
            f"<b>{res.university_code}</b> — {res.university_name}",
            "<br/>",
            f"• {t('audit_paragraphs')}: <b>{res.paragraphs_count}</b>",
            f"• {t('audit_chapters')}: <b>{res.chapters_count}</b>",
            f"• {t('audit_headings')}: <b>{res.headings_count}</b>",
            f"• {t('audit_tables')}: <b>{res.tables_count}</b>",
            f"• {t('audit_images')}: <b>{res.images_count}</b>",
            f"• {t('audit_landscape')}: <b>{res.landscape_pages_count}</b>",
            f"• {t('audit_captions')}: <b>{res.captions_count}</b>",
            f"• {t('audit_renumbered')}: <b>{res.renumbered_count}</b>",
            f"• {t('audit_refs')}: <b>{res.references_count}</b>",
            f"• {t('audit_cleaned')}: <b>{res.cleaned_issues}</b>",
            "<br/>",
            f"{t('audit_output')}:<br/><code>{res.output_path}</code>",
        ]
        if res.warnings:
            lines.append("<br/>")
            lines.append(f"<b>⚠ {t('audit_warnings_title', count=len(res.warnings))}</b>")
            for w in res.warnings[:8]:
                lines.append(f"– {w}")
        else:
            lines.append("<br/>")
            lines.append(f"✅ {t('audit_no_warnings')}")
        self.summary_body.setText("<br/>".join(lines))

    def _on_format_error(self, err: str) -> None:
        self.btn_process.setEnabled(True)
        self.btn_batch_run.setEnabled(True)
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.status_label.setText(f"❌ {self.tr_mgr.t('status_error')} {err}")
        QMessageBox.critical(self, __app_name__, err)

    def _open_last_file(self) -> None:
        if not self.last_output_path or not self.last_output_path.exists():
            return
        if sys.platform.startswith("win"):
            os.startfile(str(self.last_output_path))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(self.last_output_path)])
        else:
            subprocess.Popen(["xdg-open", str(self.last_output_path)])

    def _open_last_folder(self) -> None:
        if not self.last_output_path:
            return
        folder = self.last_output_path.parent
        if sys.platform.startswith("win"):
            os.startfile(str(folder))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(folder)])
        else:
            subprocess.Popen(["xdg-open", str(folder)])

    # ---- BATCH ----
    def _add_batch_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            self.tr_mgr.t("btn_add_files"),
            "",
            "Report files (*.docx *.txt *.md);;All files (*.*)",
        )
        for p in paths:
            fp = Path(p)
            if fp not in self.batch_files:
                self.batch_files.append(fp)
                self.batch_list.addItem(str(fp))
        if self.batch_files:
            self.batch_status.setText(f"{len(self.batch_files)} files")

    def _clear_batch_files(self) -> None:
        self.batch_files.clear()
        self.batch_list.clear()
        self.batch_progress.setValue(0)
        self.batch_status.setText(self.tr_mgr.t("batch_empty"))

    def _run_batch_format(self) -> None:
        t = self.tr_mgr.t
        if not self.selected_preset or not self.batch_files:
            QMessageBox.warning(self, __app_name__, t("msg_no_file"))
            return
        self.btn_batch_run.setEnabled(False)
        self.batch_progress.setRange(0, len(self.batch_files))
        self.batch_progress.setValue(0)
        self._worker = FormatWorker(
            files=list(self.batch_files),
            preset=self.selected_preset,
            output_dir=self.default_output_dir,
            cover=self._gather_cover(),
            options=self._gather_options(),
        )
        self._worker.progress.connect(lambda done, total: self.batch_progress.setValue(done))
        self._worker.failed.connect(self._on_format_error)
        self._worker.all_done.connect(self._on_batch_done)
        self._worker.start()

    def _on_batch_done(self, results: list[ProcessResult]) -> None:
        self.btn_batch_run.setEnabled(True)
        if results:
            self.last_output_path = results[-1].output_path
        self.batch_status.setText(f"✅ {self.tr_mgr.t('status_done')} ({len(results)} files)")

    def _choose_output_dir(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, self.tr_mgr.t("settings_output_dir"))
        if folder:
            self.default_output_dir = Path(folder)
            self.set_out_val.setText(folder)
