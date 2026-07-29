# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'crawler_config.ui'
##
## Created by: Qt User Interface Compiler version 6.11.0
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QFormLayout, QGroupBox, QHBoxLayout,
    QLabel, QListWidget, QListWidgetItem, QPlainTextEdit,
    QPushButton, QSizePolicy, QSpinBox, QTextEdit,
    QVBoxLayout, QWidget, QCheckBox)

class Ui_CrawlerConfigUI(object):
    def setupUi(self, CrawlerConfigUI):
        if not CrawlerConfigUI.objectName():
            CrawlerConfigUI.setObjectName(u"CrawlerConfigUI")
        CrawlerConfigUI.resize(700, 850)
        self.main_layout = QVBoxLayout(CrawlerConfigUI)
        self.main_layout.setObjectName(u"main_layout")
        self.group_profile = QGroupBox(CrawlerConfigUI)
        self.group_profile.setObjectName(u"group_profile")
        self.layout_profile = QVBoxLayout(self.group_profile)
        self.layout_profile.setObjectName(u"layout_profile")
        self.lbl_thread_count = QLabel(self.group_profile)
        self.lbl_thread_count.setObjectName(u"lbl_thread_count")

        self.layout_profile.addWidget(self.lbl_thread_count)

        self.list_udd = QListWidget(self.group_profile)
        self.list_udd.setObjectName(u"list_udd")

        self.layout_profile.addWidget(self.list_udd)

        self.btn_layout = QHBoxLayout()
        self.btn_layout.setObjectName(u"btn_layout")
        self.btn_add_udd = QPushButton(self.group_profile)
        self.btn_add_udd.setObjectName(u"btn_add_udd")

        self.btn_layout.addWidget(self.btn_add_udd)

        self.btn_remove_udd = QPushButton(self.group_profile)
        self.btn_remove_udd.setObjectName(u"btn_remove_udd")

        self.btn_layout.addWidget(self.btn_remove_udd)


        self.layout_profile.addLayout(self.btn_layout)


        self.main_layout.addWidget(self.group_profile)

        self.group_keywords = QGroupBox(CrawlerConfigUI)
        self.group_keywords.setObjectName(u"group_keywords")
        self.layout_keywords = QHBoxLayout(self.group_keywords)
        self.layout_keywords.setObjectName(u"layout_keywords")
        self.layout_positive = QVBoxLayout()
        self.layout_positive.setObjectName(u"layout_positive")
        self.lbl_positive = QLabel(self.group_keywords)
        self.lbl_positive.setObjectName(u"lbl_positive")

        self.layout_positive.addWidget(self.lbl_positive)

        self.txt_positive_kw = QTextEdit(self.group_keywords)
        self.txt_positive_kw.setObjectName(u"txt_positive_kw")

        self.layout_positive.addWidget(self.txt_positive_kw)


        self.layout_keywords.addLayout(self.layout_positive)

        self.layout_negative = QVBoxLayout()
        self.layout_negative.setObjectName(u"layout_negative")
        self.lbl_negative = QLabel(self.group_keywords)
        self.lbl_negative.setObjectName(u"lbl_negative")

        self.layout_negative.addWidget(self.lbl_negative)

        self.txt_negative_kw = QTextEdit(self.group_keywords)
        self.txt_negative_kw.setObjectName(u"txt_negative_kw")

        self.layout_negative.addWidget(self.txt_negative_kw)


        self.layout_keywords.addLayout(self.layout_negative)


        self.main_layout.addWidget(self.group_keywords)

        self.group_runtime = QGroupBox(CrawlerConfigUI)
        self.group_runtime.setObjectName(u"group_runtime")
        self.layout_runtime = QFormLayout(self.group_runtime)
        self.layout_runtime.setObjectName(u"layout_runtime")
        self.lbl_groups = QLabel(self.group_runtime)
        self.lbl_groups.setObjectName(u"lbl_groups")

        self.layout_runtime.setWidget(0, QFormLayout.ItemRole.LabelRole, self.lbl_groups)

        self.spin_groups = QSpinBox(self.group_runtime)
        self.spin_groups.setObjectName(u"spin_groups")
        self.spin_groups.setMinimum(1)
        self.spin_groups.setMaximum(200)
        self.spin_groups.setValue(5)

        self.layout_runtime.setWidget(0, QFormLayout.ItemRole.FieldRole, self.spin_groups)

        self.lbl_posts = QLabel(self.group_runtime)
        self.lbl_posts.setObjectName(u"lbl_posts")

        self.layout_runtime.setWidget(1, QFormLayout.ItemRole.LabelRole, self.lbl_posts)

        self.spin_posts = QSpinBox(self.group_runtime)
        self.spin_posts.setObjectName(u"spin_posts")
        self.spin_posts.setMinimum(1)
        self.spin_posts.setMaximum(500)
        self.spin_posts.setValue(20)

        self.layout_runtime.setWidget(1, QFormLayout.ItemRole.FieldRole, self.spin_posts)

        self.chk_show_window = QCheckBox(self.group_runtime)
        self.chk_show_window.setObjectName(u"chk_show_window")
        self.chk_show_window.setChecked(False)
        self.layout_runtime.addRow(self.chk_show_window)


        self.main_layout.addWidget(self.group_runtime)

        self.btn_start = QPushButton(CrawlerConfigUI)
        self.btn_start.setObjectName(u"btn_start")
        self.btn_start.setMinimumSize(QSize(0, 50))

        self.main_layout.addWidget(self.btn_start)

        self.group_log = QGroupBox(CrawlerConfigUI)
        self.group_log.setObjectName(u"group_log")
        self.layout_log = QVBoxLayout(self.group_log)
        self.layout_log.setObjectName(u"layout_log")
        self.log_console = QPlainTextEdit(self.group_log)
        self.log_console.setObjectName(u"log_console")
        self.log_console.setReadOnly(True)

        self.layout_log.addWidget(self.log_console)


        self.main_layout.addWidget(self.group_log)


        self.retranslateUi(CrawlerConfigUI)

        QMetaObject.connectSlotsByName(CrawlerConfigUI)
    # setupUi

    def retranslateUi(self, CrawlerConfigUI):
        CrawlerConfigUI.setWindowTitle(QCoreApplication.translate("CrawlerConfigUI", u"Facebook Crawler System", None))
        self.group_profile.setTitle(QCoreApplication.translate("CrawlerConfigUI", u"1. Profile Management (User Data Dir)", None))
        self.lbl_thread_count.setStyleSheet(QCoreApplication.translate("CrawlerConfigUI", u"font-weight: bold; color: #e74c3c;", None))
        self.lbl_thread_count.setText(QCoreApplication.translate("CrawlerConfigUI", u"Expected number of threads: 0", None))
        self.btn_add_udd.setText(QCoreApplication.translate("CrawlerConfigUI", u"\u2795 Add Profile Folder", None))
        self.btn_remove_udd.setText(QCoreApplication.translate("CrawlerConfigUI", u"\u2796 Remove Selected", None))
        self.group_keywords.setTitle(QCoreApplication.translate("CrawlerConfigUI", u"2. Filters (Keywords)", None))
        self.lbl_positive.setText(QCoreApplication.translate("CrawlerConfigUI", u"\u2705 Targets (e.g. owner):", None))
        self.txt_positive_kw.setHtml(QCoreApplication.translate("CrawlerConfigUI", u"<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
"<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
"p, li { white-space: pre-wrap; }\n"
"</style></head><body style=\" font-family:'.AppleSystemUIFont'; font-size:13pt; font-weight:400; font-style:normal;\">\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\">ch\u00ednh ch\u1ee7</p></body></html>", None))
        self.txt_positive_kw.setPlaceholderText(QCoreApplication.translate("CrawlerConfigUI", u"owner\n"
"direct\n"
"landlord", None))
        self.lbl_negative.setText(QCoreApplication.translate("CrawlerConfigUI", u"\u274c Blacklist (e.g. broker):", None))
        self.txt_negative_kw.setPlaceholderText(QCoreApplication.translate("CrawlerConfigUI", u"broker\n"
"commission\n"
"agency", None))
        self.group_runtime.setTitle(QCoreApplication.translate("CrawlerConfigUI", u"3. Limits", None))
        self.lbl_groups.setText(QCoreApplication.translate("CrawlerConfigUI", u"Groups per thread:", None))
        self.lbl_posts.setText(QCoreApplication.translate("CrawlerConfigUI", u"Posts per group:", None))
        self.chk_show_window.setText(QCoreApplication.translate("CrawlerConfigUI", u"Show browsers", None))
        self.btn_start.setStyleSheet(QCoreApplication.translate("CrawlerConfigUI", u"QPushButton { background-color: #27ae60; color: white; font-weight: bold; border-radius: 5px; }\n"
"QPushButton:disabled { background-color: #7f8c8d; }", None))
        self.btn_start.setText(QCoreApplication.translate("CrawlerConfigUI", u"\U0001f680 START CRAWLING SYSTEM", None))
        self.group_log.setTitle(QCoreApplication.translate("CrawlerConfigUI", u"4. System Log", None))
        self.log_console.setStyleSheet(QCoreApplication.translate("CrawlerConfigUI", u"background-color: #1e1e1e; \n"
"color: #00ff00; \n"
"font-size: 11px;", None))
    # retranslateUi

