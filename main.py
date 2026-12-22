# -*- coding: utf-8 -*-
"""元气Downloader —— 图形界面（完全重写）。

字号用 QFont 显式设置到每个控件，不依赖 QSS 的 font-size，
避免在部分 Windows 环境下被系统字体覆盖导致字小。
"""
import os
import sys

from PyQt5.QtGui import QIcon, QFont
from PyQt5.QtWidgets import (QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout,
                             QComboBox, QHBoxLayout, QFileDialog, QSpinBox, QMessageBox,
                             QFrame, QPlainTextEdit, QSizePolicy)
from PyQt5 import QtCore, QtWidgets
from PyQt5.QtCore import pyqtSlot

from spider import Spider
import theme as T

# ---- 排版尺度 ----
WIN_W, WIN_H = 900, 760
MARGIN = 28
CARD_PAD = 24
GAP = 16
ROW_GAP = 12
LABEL_W = 120
INPUT_H = 48
BUTTON_H = 48
PRIMARY_H = 52


def _font(pt, bold=False):
    f = QFont(T.FONT_FAMILY)
    f.setPointSize(pt)
    f.setBold(bold)
    return f


class _PathRowMixin:
    """保存位置一行的公共逻辑。"""

    def openFolderDialog(self, lineEdit):
        start = lineEdit.text().strip() or os.path.expanduser("~")
        folder = QFileDialog.getExistingDirectory(self, '选择保存位置', start)
        if folder:
            lineEdit.setText(folder)

    def _require_dir(self, lineEdit):
        path = lineEdit.text().strip()
        if not path:
            QMessageBox.warning(self, '请选择保存位置',
                                '还没有选择保存位置。\n\n请点击“浏览”选择一个文件夹后再开始下载。')
            lineEdit.setFocus()
            return None
        if not os.path.isdir(path):
            QMessageBox.warning(self, '保存位置无效',
                                '这个文件夹不存在：\n{}\n\n请重新选择。'.format(path))
            lineEdit.setFocus()
            return None
        return path


class LinkPanel(QWidget, _PathRowMixin):
    """模式一：按链接 / wid 下载单个壁纸。"""

    def __init__(self, host):
        super().__init__()
        self.host = host

        self.urlEdit = QLineEdit()
        self.urlEdit.setPlaceholderText('粘贴壁纸链接，或直接输入 wid / dwid')
        self.urlEdit.setMinimumHeight(INPUT_H)
        self.urlEdit.setFont(_font(T.PT_INPUT))

        self.dirEdit = QLineEdit()
        self.dirEdit.setPlaceholderText('点击右侧“浏览”选择文件夹')
        self.dirEdit.setReadOnly(True)
        self.dirEdit.setMinimumHeight(INPUT_H)
        self.dirEdit.setFont(_font(T.PT_INPUT))

        self.browseBtn = QPushButton('浏览')
        self.browseBtn.setMinimumHeight(INPUT_H)
        self.browseBtn.setFont(_font(T.PT_BUTTON))
        self.browseBtn.setCursor(QtCore.Qt.PointingHandCursor)
        self.browseBtn.clicked.connect(lambda: self.openFolderDialog(self.dirEdit))

        self.startBtn = QPushButton('开始下载')
        self.startBtn.setObjectName('primaryButton')
        self.startBtn.setMinimumHeight(PRIMARY_H)
        self.startBtn.setFont(_font(T.PT_BUTTON, bold=True))
        self.startBtn.setCursor(QtCore.Qt.PointingHandCursor)
        self.startBtn.clicked.connect(self.on_start)

        row1 = QHBoxLayout()
        row1.setSpacing(ROW_GAP)
        row1.addWidget(self._label('链接'))
        row1.addWidget(self.urlEdit, 1)

        row2 = QHBoxLayout()
        row2.setSpacing(ROW_GAP)
        row2.addWidget(self._label('保存位置'))
        row2.addWidget(self.dirEdit, 1)
        row2.addWidget(self.browseBtn)

        row3 = QHBoxLayout()
        row3.addStretch(1)
        row3.addWidget(self.startBtn)

        lay = QVBoxLayout()
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(GAP)
        lay.addLayout(row1)
        lay.addLayout(row2)
        lay.addLayout(row3)
        self.setLayout(lay)

    def _label(self, text):
        lb = QLabel(text)
        lb.setFixedWidth(LABEL_W)
        lb.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        lb.setFont(_font(T.PT_BASE))
        return lb

    @pyqtSlot()
    def on_start(self):
        url = self.urlEdit.text().strip()
        if not url:
            QMessageBox.warning(self, '请输入链接', '请先粘贴壁纸链接，或输入 wid。')
            self.urlEdit.setFocus()
            return
        path = self._require_dir(self.dirEdit)
        if path is None:
            return

        self.host.log('开始下载：{}'.format(url))
        self.worker = Spider.spider(url=url, path=path, func=0)
        self.worker.finished.connect(self.on_finished)
        self.worker.start()
        self.startBtn.setEnabled(False)
        self.urlEdit.setText('')

    def on_finished(self, result):
        self.host.log(str(result))
        self.startBtn.setEnabled(True)


class SearchPanel(QWidget, _PathRowMixin):
    """模式二：按关键词批量搜索下载。"""

    def __init__(self, host):
        super().__init__()
        self.host = host

        self.keywordEdit = QLineEdit()
        self.keywordEdit.setPlaceholderText('输入壁纸关键词，例如：原神')
        self.keywordEdit.setMinimumHeight(INPUT_H)
        self.keywordEdit.setFont(_font(T.PT_INPUT))

        self.pageSpin = QSpinBox()
        self.pageSpin.setMinimum(1)
        self.pageSpin.setMaximum(50)
        self.pageSpin.setValue(1)
        self.pageSpin.setMinimumHeight(INPUT_H)
        self.pageSpin.setFixedWidth(140)
        self.pageSpin.setFont(_font(T.PT_INPUT))

        self.dirEdit = QLineEdit()
        self.dirEdit.setPlaceholderText('点击右侧“浏览”选择文件夹')
        self.dirEdit.setReadOnly(True)
        self.dirEdit.setMinimumHeight(INPUT_H)
        self.dirEdit.setFont(_font(T.PT_INPUT))

        self.browseBtn = QPushButton('浏览')
        self.browseBtn.setMinimumHeight(INPUT_H)
        self.browseBtn.setFont(_font(T.PT_BUTTON))
        self.browseBtn.setCursor(QtCore.Qt.PointingHandCursor)
        self.browseBtn.clicked.connect(lambda: self.openFolderDialog(self.dirEdit))

        self.startBtn = QPushButton('开始下载')
        self.startBtn.setObjectName('primaryButton')
        self.startBtn.setMinimumHeight(PRIMARY_H)
        self.startBtn.setFont(_font(T.PT_BUTTON, bold=True))
        self.startBtn.setCursor(QtCore.Qt.PointingHandCursor)
        self.startBtn.clicked.connect(self.on_start)

        row1 = QHBoxLayout()
        row1.setSpacing(ROW_GAP)
        row1.addWidget(self._label('关键词'))
        row1.addWidget(self.keywordEdit, 1)

        row2 = QHBoxLayout()
        row2.setSpacing(ROW_GAP)
        row2.addWidget(self._label('页数'))
        row2.addWidget(self.pageSpin)
        row2.addStretch(1)

        row3 = QHBoxLayout()
        row3.setSpacing(ROW_GAP)
        row3.addWidget(self._label('保存位置'))
        row3.addWidget(self.dirEdit, 1)
        row3.addWidget(self.browseBtn)

        row4 = QHBoxLayout()
        row4.addStretch(1)
        row4.addWidget(self.startBtn)

        lay = QVBoxLayout()
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(GAP)
        lay.addLayout(row1)
        lay.addLayout(row2)
        lay.addLayout(row3)
        lay.addLayout(row4)
        self.setLayout(lay)

    def _label(self, text):
        lb = QLabel(text)
        lb.setFixedWidth(LABEL_W)
        lb.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        lb.setFont(_font(T.PT_BASE))
        return lb

    @pyqtSlot()
    def on_start(self):
        keyword = self.keywordEdit.text().strip()
        if not keyword:
            QMessageBox.warning(self, '请输入关键词', '请先输入要搜索的关键词。')
            self.keywordEdit.setFocus()
            return
        path = self._require_dir(self.dirEdit)
        if path is None:
            return

        self.host.log('开始搜索：{}（第 {} 页）'.format(keyword, self.pageSpin.value()))
        self.worker = Spider.spider(keyword=keyword, path=path,
                                    page=self.pageSpin.value(), func=1)
        self.worker.progress.connect(self.on_progress)
        self.worker.finished.connect(self.on_finished)
        self.worker.start()
        self.startBtn.setEnabled(False)
        self.keywordEdit.setText('')
        self.pageSpin.setValue(1)

    def on_progress(self, text):
        self.host.log(str(text))

    def on_finished(self, result):
        self.host.log(str(result))
        self.startBtn.setEnabled(True)


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.theme_name = 'dark' if T.detect_system_dark() else 'light'

        self.setWindowTitle('元气Downloader')
        self.setWindowIcon(QIcon('assets/Logo.png'))
        self.setMinimumSize(WIN_W, WIN_H)
        self.resize(WIN_W, WIN_H)

        # ---- 顶部 ----
        self.titleLabel = QLabel('元气Downloader')
        self.titleLabel.setObjectName('titleLabel')
        self.titleLabel.setFont(_font(T.PT_TITLE, bold=True))

        self.subLabel = QLabel('元气桌面动态壁纸下载工具')
        self.subLabel.setObjectName('subLabel')
        self.subLabel.setFont(_font(T.PT_SUB))

        self.themeBtn = QPushButton('')
        self.themeBtn.setObjectName('themeButton')
        self.themeBtn.setMinimumHeight(40)
        self.themeBtn.setFont(_font(T.PT_SUB))
        self.themeBtn.setCursor(QtCore.Qt.PointingHandCursor)
        self.themeBtn.clicked.connect(self.toggle_theme)

        titleBox = QVBoxLayout()
        titleBox.setSpacing(2)
        titleBox.addWidget(self.titleLabel)
        titleBox.addWidget(self.subLabel)

        header = QHBoxLayout()
        header.setSpacing(12)
        header.addLayout(titleBox)
        header.addStretch(1)
        header.addWidget(self.themeBtn, 0, QtCore.Qt.AlignTop)

        # ---- 模式选择 ----
        self.modeCombo = QComboBox()
        self.modeCombo.addItems(['输入链接', '输入搜索关键词'])
        self.modeCombo.setMinimumHeight(INPUT_H)
        self.modeCombo.setFont(_font(T.PT_INPUT))
        self.modeCombo.currentIndexChanged.connect(self.switch_mode)

        # ---- 表单卡片 ----
        self.linkPanel = LinkPanel(self)
        self.searchPanel = SearchPanel(self)

        self.formCard = QFrame()
        self.formCard.setObjectName('card')
        formLay = QVBoxLayout()
        formLay.setContentsMargins(CARD_PAD, CARD_PAD, CARD_PAD, CARD_PAD)
        formLay.setSpacing(GAP)
        formLay.addWidget(self.modeCombo)
        formLay.addWidget(self.linkPanel)
        formLay.addWidget(self.searchPanel)
        self.formCard.setLayout(formLay)

        # ---- 日志区 ----
        self.logLabel = QLabel('运行日志')
        self.logLabel.setFont(_font(T.PT_BASE, bold=True))

        self.logView = QPlainTextEdit()
        self.logView.setObjectName('logView')
        self.logView.setReadOnly(True)
        self.logView.setFont(_font(T.PT_LOG))
        self.logView.setMinimumHeight(180)
        self.logView.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        # ---- 总布局 ----
        root = QVBoxLayout()
        root.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)
        root.setSpacing(GAP)
        root.addLayout(header)
        root.addWidget(self.formCard)
        root.addWidget(self.logLabel)
        root.addWidget(self.logView, 1)
        self.setLayout(root)

        self.searchPanel.hide()
        self.apply_theme()

    # ---- 日志 ----
    def log(self, text):
        self.logView.appendPlainText(str(text))

    # ---- 模式切换 ----
    def switch_mode(self, index):
        self.linkPanel.setVisible(index == 0)
        self.searchPanel.setVisible(index == 1)

    # ---- 主题 ----
    def apply_theme(self):
        app = QtWidgets.QApplication.instance()
        if app is not None:
            app.setStyleSheet(T.build_qss(self.theme_name))
        self.themeBtn.setText('浅色模式' if self.theme_name == 'dark' else '深色模式')

    def toggle_theme(self):
        self.theme_name = 'light' if self.theme_name == 'dark' else 'dark'
        self.apply_theme()


if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
