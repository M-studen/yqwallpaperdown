# -*- coding: utf-8 -*-
"""元气Downloader 配色与字体。

字体不再通过 QSS 的 font-size 控制（在部分 Windows 环境下会被系统字体覆盖），
改为在 main.py 里用 QFont 显式设置到每个控件上。这里只负责颜色。
"""

PALETTES = {
    "light": {
        "bg":        "#f2f4f7",
        "card":      "#ffffff",
        "panel":     "#ffffff",
        "text":      "#1b1f24",
        "muted":     "#667085",
        "accent":    "#e8590c",
        "accent_hi": "#ff7a3d",
        "accent_lo": "#c94a08",
        "on_accent": "#ffffff",
        "border":    "#d8dee6",
        "border_hi": "#b6bfca",
        "hover":     "#fff1e8",
        "sel_bg":    "#ffd9c2",
        "sel_fg":    "#1b1f24",
        "disabled":  "#a8b0ba",
        "scroll":    "#c3c9d1",
        "log_bg":    "#fbfcfd",
    },
    "dark": {
        "bg":        "#14161a",
        "card":      "#1c2026",
        "panel":     "#22272e",
        "text":      "#e8eaed",
        "muted":     "#98a2ae",
        "accent":    "#ff7a3d",
        "accent_hi": "#ff9560",
        "accent_lo": "#e0621f",
        "on_accent": "#14161a",
        "border":    "#333a44",
        "border_hi": "#4a525d",
        "hover":     "#2a3038",
        "sel_bg":    "#5a3a26",
        "sel_fg":    "#ffffff",
        "disabled":  "#5d646e",
        "scroll":    "#454c56",
        "log_bg":    "#171a1f",
    },
}

# 字号（pt）。96 DPI 下 1pt ≈ 1.33px。
FONT_FAMILY = "Microsoft YaHei UI"
PT_TITLE = 24      # 标题
PT_SUB = 11        # 副标题
PT_BASE = 13       # 正文 / 标签
PT_INPUT = 13      # 输入框
PT_BUTTON = 13     # 按钮
PT_LOG = 12        # 日志
PT_SMALL = 11      # 提示

QSS_TEMPLATE = """
QWidget {{
    background-color: {bg};
    color: {text};
    selection-background-color: {sel_bg};
    selection-color: {sel_fg};
}}

QFrame#card {{
    background-color: {card};
    border: 1px solid {border};
    border-radius: 12px;
}}

QLabel {{
    background: transparent;
    color: {text};
}}

QLabel#titleLabel {{
    color: {accent};
    font-weight: 700;
}}

QLabel#subLabel {{
    color: {muted};
}}

QLineEdit, QSpinBox, QComboBox {{
    background-color: {panel};
    color: {text};
    border: 2px solid {border};
    border-radius: 8px;
    padding: 8px 12px;
}}

QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{
    border: 2px solid {accent};
}}

QLineEdit:read-only {{
    background-color: {bg};
    color: {muted};
}}

QLineEdit:disabled, QSpinBox:disabled, QComboBox:disabled {{
    color: {disabled};
    border-color: {border};
}}

QComboBox {{
    padding-right: 34px;
}}

QComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: center right;
    width: 30px;
    border: none;
    background: transparent;
}}

QComboBox::down-arrow {{
    image: url({arrow_down});
    width: 14px;
    height: 14px;
    margin-right: 10px;
}}

QComboBox QAbstractItemView {{
    background-color: {panel};
    color: {text};
    border: 2px solid {border};
    border-radius: 8px;
    outline: none;
    padding: 6px;
    selection-background-color: {sel_bg};
    selection-color: {sel_fg};
}}

QSpinBox::up-button, QSpinBox::down-button {{
    width: 26px;
    border: none;
    background: transparent;
}}

QSpinBox::up-arrow {{
    image: url({arrow_up});
    width: 12px;
    height: 12px;
}}

QSpinBox::down-arrow {{
    image: url({arrow_down});
    width: 12px;
    height: 12px;
}}

QPushButton {{
    background-color: {panel};
    color: {accent};
    border: 2px solid {accent};
    border-radius: 8px;
    padding: 8px 20px;
    font-weight: 600;
}}

QPushButton:hover {{
    background-color: {hover};
    border-color: {accent_hi};
    color: {accent_hi};
}}

QPushButton:pressed {{
    background-color: {accent};
    color: {on_accent};
    border-color: {accent_lo};
}}

QPushButton:disabled {{
    color: {disabled};
    border-color: {border};
    background-color: {bg};
}}

QPushButton#primaryButton {{
    background-color: {accent};
    color: {on_accent};
    border: 2px solid {accent};
}}

QPushButton#primaryButton:hover {{
    background-color: {accent_hi};
    border-color: {accent_hi};
}}

QPushButton#primaryButton:pressed {{
    background-color: {accent_lo};
}}

QPushButton#primaryButton:disabled {{
    background-color: {border};
    border-color: {border};
    color: {disabled};
}}

QPushButton#themeButton {{
    background-color: transparent;
    color: {muted};
    border: 2px solid {border};
    font-weight: 400;
}}

QPushButton#themeButton:hover {{
    color: {accent};
    border-color: {accent};
    background-color: {hover};
}}

QPlainTextEdit#logView {{
    background-color: {log_bg};
    color: {text};
    border: 1px solid {border};
    border-radius: 8px;
    padding: 10px 12px;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 14px;
    margin: 2px;
}}

QScrollBar::handle:vertical {{
    background: {scroll};
    border-radius: 6px;
    min-height: 34px;
}}

QScrollBar::handle:vertical:hover {{
    background: {accent};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

QScrollBar:horizontal {{
    background: transparent;
    height: 14px;
    margin: 2px;
}}

QScrollBar::handle:horizontal {{
    background: {scroll};
    border-radius: 6px;
    min-width: 34px;
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}

QToolTip {{
    background-color: {panel};
    color: {text};
    border: 1px solid {border};
    padding: 6px 10px;
}}

QMessageBox {{
    background-color: {bg};
}}
"""


def _arrow_paths(theme):
    import os
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
    up = os.path.join(base, "arrow_up_{}.png".format(theme))
    down = os.path.join(base, "arrow_down_{}.png".format(theme))
    if os.path.exists(up) and os.path.exists(down):
        return up, down
    try:
        from PyQt5 import QtGui, QtCore
    except ImportError:
        return "", ""
    color = PALETTES.get(theme, PALETTES["light"])["muted"]
    try:
        os.makedirs(base, exist_ok=True)
        for path, points in (
            (up, [(2, 8), (8, 2), (14, 8)]),
            (down, [(2, 4), (8, 10), (14, 4)]),
        ):
            img = QtGui.QImage(16, 12, QtGui.QImage.Format_ARGB32)
            img.fill(QtCore.Qt.transparent)
            painter = QtGui.QPainter(img)
            painter.setRenderHint(QtGui.QPainter.Antialiasing, True)
            pen = QtGui.QPen(QtGui.QColor(color))
            pen.setWidth(2)
            pen.setCapStyle(QtCore.Qt.RoundCap)
            pen.setJoinStyle(QtCore.Qt.RoundJoin)
            painter.setPen(pen)
            painter.drawPolyline(QtGui.QPolygon([QtCore.QPoint(x, y) for x, y in points]))
            painter.end()
            img.save(path, "PNG")
    except Exception:
        return "", ""
    return up, down


def build_qss(theme="light"):
    p = PALETTES.get(theme, PALETTES["light"])
    up, down = _arrow_paths(theme)
    return QSS_TEMPLATE.format(
        arrow_up=up.replace("\\", "/"),
        arrow_down=down.replace("\\", "/"),
        **p
    )


def detect_system_dark():
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        )
        try:
            value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return int(value) == 0
        finally:
            winreg.CloseKey(key)
    except Exception:
        return False
