"""Modern Light & Dark QSS stylesheets for DocuQuick."""

from __future__ import annotations

LIGHT_QSS = """
* {
    font-family: "Segoe UI", "Inter", "Noto Sans", sans-serif;
    font-size: 13px;
    color: #0F172A;
}

QMainWindow, QWidget#root {
    background-color: #F4F6FB;
}

QFrame#sidebar {
    background-color: #0F172A;
    border: none;
}

QLabel#brandTitle {
    color: #FFFFFF;
    font-size: 20px;
    font-weight: 700;
    letter-spacing: 0.4px;
}

QLabel#brandBadge {
    background-color: #1E293B;
    color: #93C5FD;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 600;
}

QLabel#sidebarCaption {
    color: #94A3B8;
    font-size: 11px;
    font-weight: 600;
}

QPushButton#navBtn {
    background-color: transparent;
    color: #CBD5E1;
    border: none;
    border-radius: 10px;
    padding: 10px 14px;
    text-align: left;
    font-size: 13px;
    font-weight: 600;
}

QPushButton#navBtn:hover {
    background-color: #1E293B;
    color: #FFFFFF;
}

QPushButton#navBtn:checked {
    background-color: #2563EB;
    color: #FFFFFF;
}

QComboBox#sidebarCombo {
    background-color: #1E293B;
    color: #F1F5F9;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 6px 10px;
}

QComboBox#sidebarCombo QAbstractItemView {
    background-color: #1E293B;
    color: #F1F5F9;
    selection-background-color: #2563EB;
}

QPushButton#themeToggleBtn {
    background-color: #1E293B;
    color: #E2E8F0;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 7px 10px;
    font-weight: 600;
}

QPushButton#themeToggleBtn:hover {
    background-color: #334155;
}

QLabel#pageTitle {
    font-size: 24px;
    font-weight: 700;
    color: #0F172A;
}

QLabel#pageSubtitle {
    font-size: 13px;
    color: #475569;
}

QFrame#card {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
}

QFrame#presetCard {
    background-color: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-radius: 12px;
}

QLabel#sectionLabel {
    font-size: 14px;
    font-weight: 700;
    color: #1E293B;
}

QLabel#mutedLabel {
    font-size: 12px;
    color: #64748B;
}

QLabel#metricValue {
    font-size: 13px;
    font-weight: 700;
    color: #0F172A;
}

QLabel#badgeVerified {
    background-color: #DCFCE7;
    color: #166534;
    border: 1px solid #BBF7D0;
    border-radius: 10px;
    padding: 2px 10px;
    font-size: 11px;
    font-weight: 700;
}

QLabel#badgeStandard {
    background-color: #DBEAFE;
    color: #1E40AF;
    border: 1px solid #BFDBFE;
    border-radius: 10px;
    padding: 2px 10px;
    font-size: 11px;
    font-weight: 700;
}

QFrame#dropZone {
    background-color: #F8FAFC;
    border: 2px dashed #93C5FD;
    border-radius: 14px;
}

QFrame#dropZone[dragActive="true"] {
    background-color: #EFF6FF;
    border: 2px dashed #2563EB;
}

QLineEdit, QComboBox {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 9px;
    padding: 8px 12px;
    color: #0F172A;
}

QLineEdit:focus, QComboBox:focus {
    border: 1px solid #2563EB;
}

QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    color: #0F172A;
    selection-background-color: #DBEAFE;
    selection-color: #1E3A8A;
    border: 1px solid #CBD5E1;
}

QPushButton#primaryBtn {
    background-color: #2563EB;
    color: #FFFFFF;
    border: none;
    border-radius: 10px;
    padding: 12px 22px;
    font-size: 14px;
    font-weight: 700;
}

QPushButton#primaryBtn:hover {
    background-color: #1D4ED8;
}

QPushButton#primaryBtn:disabled {
    background-color: #94A3B8;
}

QPushButton#secondaryBtn {
    background-color: #FFFFFF;
    color: #1E293B;
    border: 1px solid #CBD5E1;
    border-radius: 9px;
    padding: 8px 14px;
    font-weight: 600;
}

QPushButton#secondaryBtn:hover {
    background-color: #F1F5F9;
    border-color: #94A3B8;
}

QPushButton#successBtn {
    background-color: #059669;
    color: #FFFFFF;
    border: none;
    border-radius: 9px;
    padding: 8px 14px;
    font-weight: 600;
}

QPushButton#successBtn:hover {
    background-color: #047857;
}

QCheckBox {
    spacing: 8px;
    color: #1E293B;
}

QProgressBar {
    background-color: #E2E8F0;
    border: none;
    border-radius: 5px;
    height: 8px;
    text-align: center;
}

QProgressBar::chunk {
    background-color: #2563EB;
    border-radius: 5px;
}

QTableWidget {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    gridline-color: #F1F5F9;
    selection-background-color: #DBEAFE;
    selection-color: #0F172A;
}

QHeaderView::section {
    background-color: #F8FAFC;
    color: #334155;
    padding: 8px;
    border: none;
    border-bottom: 1px solid #E2E8F0;
    font-weight: 700;
}

QListWidget {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 6px;
}

QScrollArea, QWidget#scrollContent {
    border: none;
    background-color: #F4F6FB;
}
"""

DARK_QSS = """
* {
    font-family: "Segoe UI", "Inter", "Noto Sans", sans-serif;
    font-size: 13px;
    color: #F1F5F9;
}

QMainWindow, QWidget#root {
    background-color: #0B1120;
}

QFrame#sidebar {
    background-color: #020617;
    border-right: 1px solid #1E293B;
}

QLabel#brandTitle {
    color: #FFFFFF;
    font-size: 20px;
    font-weight: 700;
}

QLabel#brandBadge {
    background-color: #1E293B;
    color: #60A5FA;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 600;
}

QLabel#sidebarCaption {
    color: #64748B;
    font-size: 11px;
    font-weight: 600;
}

QPushButton#navBtn {
    background-color: transparent;
    color: #94A3B8;
    border: none;
    border-radius: 10px;
    padding: 10px 14px;
    text-align: left;
    font-size: 13px;
    font-weight: 600;
}

QPushButton#navBtn:hover {
    background-color: #1E293B;
    color: #FFFFFF;
}

QPushButton#navBtn:checked {
    background-color: #2563EB;
    color: #FFFFFF;
}

QComboBox#sidebarCombo {
    background-color: #0F172A;
    color: #F1F5F9;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 6px 10px;
}

QComboBox#sidebarCombo QAbstractItemView {
    background-color: #0F172A;
    color: #F1F5F9;
    selection-background-color: #2563EB;
}

QPushButton#themeToggleBtn {
    background-color: #0F172A;
    color: #E2E8F0;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 7px 10px;
    font-weight: 600;
}

QPushButton#themeToggleBtn:hover {
    background-color: #1E293B;
}

QLabel#pageTitle {
    font-size: 24px;
    font-weight: 700;
    color: #F8FAFC;
}

QLabel#pageSubtitle {
    font-size: 13px;
    color: #94A3B8;
}

QFrame#card {
    background-color: #0F172A;
    border: 1px solid #1E293B;
    border-radius: 14px;
}

QFrame#presetCard {
    background-color: #131C31;
    border: 1px solid #26354F;
    border-radius: 12px;
}

QLabel#sectionLabel {
    font-size: 14px;
    font-weight: 700;
    color: #E2E8F0;
}

QLabel#mutedLabel {
    font-size: 12px;
    color: #94A3B8;
}

QLabel#metricValue {
    font-size: 13px;
    font-weight: 700;
    color: #F8FAFC;
}

QLabel#badgeVerified {
    background-color: #064E3B;
    color: #6EE7B7;
    border: 1px solid #047857;
    border-radius: 10px;
    padding: 2px 10px;
    font-size: 11px;
    font-weight: 700;
}

QLabel#badgeStandard {
    background-color: #1E3A8A;
    color: #93C5FD;
    border: 1px solid #1D4ED8;
    border-radius: 10px;
    padding: 2px 10px;
    font-size: 11px;
    font-weight: 700;
}

QFrame#dropZone {
    background-color: #0B1222;
    border: 2px dashed #3B82F6;
    border-radius: 14px;
}

QFrame#dropZone[dragActive="true"] {
    background-color: #172554;
    border: 2px dashed #60A5FA;
}

QLineEdit, QComboBox {
    background-color: #0B1222;
    border: 1px solid #334155;
    border-radius: 9px;
    padding: 8px 12px;
    color: #F1F5F9;
}

QLineEdit:focus, QComboBox:focus {
    border: 1px solid #3B82F6;
}

QComboBox QAbstractItemView {
    background-color: #0F172A;
    color: #F1F5F9;
    selection-background-color: #1D4ED8;
    selection-color: #FFFFFF;
    border: 1px solid #334155;
}

QPushButton#primaryBtn {
    background-color: #2563EB;
    color: #FFFFFF;
    border: none;
    border-radius: 10px;
    padding: 12px 22px;
    font-size: 14px;
    font-weight: 700;
}

QPushButton#primaryBtn:hover {
    background-color: #3B82F6;
}

QPushButton#primaryBtn:disabled {
    background-color: #334155;
    color: #94A3B8;
}

QPushButton#secondaryBtn {
    background-color: #1E293B;
    color: #E2E8F0;
    border: 1px solid #334155;
    border-radius: 9px;
    padding: 8px 14px;
    font-weight: 600;
}

QPushButton#secondaryBtn:hover {
    background-color: #334155;
}

QPushButton#successBtn {
    background-color: #059669;
    color: #FFFFFF;
    border: none;
    border-radius: 9px;
    padding: 8px 14px;
    font-weight: 600;
}

QPushButton#successBtn:hover {
    background-color: #10B981;
}

QCheckBox {
    spacing: 8px;
    color: #E2E8F0;
}

QProgressBar {
    background-color: #1E293B;
    border: none;
    border-radius: 5px;
    height: 8px;
    text-align: center;
}

QProgressBar::chunk {
    background-color: #3B82F6;
    border-radius: 5px;
}

QTableWidget {
    background-color: #0F172A;
    border: 1px solid #1E293B;
    border-radius: 10px;
    gridline-color: #1E293B;
    selection-background-color: #1E3A8A;
    selection-color: #FFFFFF;
}

QHeaderView::section {
    background-color: #131C31;
    color: #CBD5E1;
    padding: 8px;
    border: none;
    border-bottom: 1px solid #1E293B;
    font-weight: 700;
}

QListWidget {
    background-color: #0F172A;
    border: 1px solid #1E293B;
    border-radius: 10px;
    padding: 6px;
}

QScrollArea, QWidget#scrollContent {
    border: none;
    background-color: #0B1120;
}
"""
