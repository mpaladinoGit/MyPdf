"""
MyPDF Studio - Temas Visuais (Windows 11 Fluent Dark & Light)
"""

DARK_STYLE = """
QMainWindow, QDialog {
    background-color: #0f172a;
    color: #f1f5f9;
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
}
QWidget {
    color: #f1f5f9;
    font-family: "Segoe UI", sans-serif;
}
QTabWidget::pane {
    border: 1px solid #1e293b;
    background-color: #0f172a;
}
QTabBar::tab {
    background-color: #1e293b;
    color: #94a3b8;
    padding: 8px 16px;
    margin-right: 3px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    font-weight: 600;
}
QTabBar::tab:selected {
    background-color: #dc2626;
    color: #ffffff;
}
QTabBar::tab:hover:!selected {
    background-color: #334155;
    color: #f8fafc;
}
QToolBar {
    background-color: #1e293b;
    border-bottom: 1px solid #334155;
    spacing: 2px;
    padding: 3px 6px;
}
QToolButton {
    background-color: transparent;
    color: #e2e8f0;
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 4px 7px;
    font-size: 11.5px;
    font-weight: 500;
}
QToolButton:hover {
    background-color: #334155;
    border: 1px solid #475569;
}
QToolButton:checked {
    background-color: #dc2626;
    color: #ffffff;
    border: 1px solid #ef4444;
    font-weight: 600;
}
QPushButton {
    background-color: #2563eb;
    color: #ffffff;
    border: none;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #1d4ed8;
}
QPushButton:disabled {
    background-color: #334155;
    color: #64748b;
}
QPushButton#dangerBtn {
    background-color: #dc2626;
}
QPushButton#dangerBtn:hover {
    background-color: #b91c1c;
}
QPushButton#secondaryBtn {
    background-color: #334155;
    color: #e2e8f0;
}
QPushButton#secondaryBtn:hover {
    background-color: #475569;
}
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #1e293b;
    color: #f8fafc;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 5px 8px;
}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus {
    border: 1px solid #3b82f6;
}
QListWidget {
    background-color: #1e293b;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 4px;
}
QListWidget::item {
    padding: 6px;
    border-radius: 5px;
}
QListWidget::item:selected {
    background-color: #2563eb;
    color: #ffffff;
}
QListWidget::item:hover:!selected {
    background-color: #334155;
}
QScrollArea {
    background-color: #0b1120;
    border: none;
}
QStatusBar {
    background-color: #1e293b;
    color: #94a3b8;
    border-top: 1px solid #334155;
}
QGroupBox {
    border: 1px solid #334155;
    border-radius: 8px;
    margin-top: 10px;
    padding-top: 10px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 5px;
    color: #93c5fd;
}
QProgressBar {
    background-color: #1e293b;
    border: 1px solid #334155;
    border-radius: 6px;
    text-align: center;
    color: #ffffff;
}
QProgressBar::chunk {
    background-color: #dc2626;
    border-radius: 5px;
}
"""

LIGHT_STYLE = """
QMainWindow, QDialog {
    background-color: #f8fafc;
    color: #0f172a;
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
}
QWidget {
    color: #0f172a;
    font-family: "Segoe UI", sans-serif;
}
QTabWidget::pane {
    border: 1px solid #cbd5e1;
    background-color: #f8fafc;
}
QTabBar::tab {
    background-color: #e2e8f0;
    color: #475569;
    padding: 8px 16px;
    margin-right: 3px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    font-weight: 600;
}
QTabBar::tab:selected {
    background-color: #dc2626;
    color: #ffffff;
}
QTabBar::tab:hover:!selected {
    background-color: #cbd5e1;
    color: #0f172a;
}
QToolBar {
    background-color: #ffffff;
    border-bottom: 1px solid #cbd5e1;
    spacing: 4px;
    padding: 4px 8px;
}
QToolButton {
    background-color: transparent;
    color: #1e293b;
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 5px 9px;
    font-size: 12px;
    font-weight: 500;
}
QToolButton:hover {
    background-color: #f1f5f9;
    border: 1px solid #cbd5e1;
}
QToolButton:checked {
    background-color: #dc2626;
    color: #ffffff;
    border: 1px solid #b91c1c;
    font-weight: 600;
}
QPushButton {
    background-color: #2563eb;
    color: #ffffff;
    border: none;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #1d4ed8;
}
QPushButton#dangerBtn {
    background-color: #dc2626;
}
QPushButton#secondaryBtn {
    background-color: #e2e8f0;
    color: #1e293b;
}
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 5px 8px;
}
QListWidget {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 4px;
}
QListWidget::item:selected {
    background-color: #2563eb;
    color: #ffffff;
}
QScrollArea {
    background-color: #e2e8f0;
    border: none;
}
QStatusBar {
    background-color: #ffffff;
    color: #475569;
    border-top: 1px solid #cbd5e1;
}
"""
