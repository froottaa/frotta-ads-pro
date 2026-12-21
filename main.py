# -*- coding: utf-8 -*-
"""frotta ads pro - واجهة PySide6 لإدارة تطبيقات أندرويد عبر ADB."""
from __future__ import annotations

import functools
import html
import sys
from functools import lru_cache
from pathlib import Path
from typing import Callable, Dict, List, Optional, Set

from PySide6.QtCore import QSettings, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (QBrush, QColor, QFont, QIcon, QLinearGradient, QPainter,
                           QPainterPath, QPixmap)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QDialog, QFileDialog, QFrame, QGraphicsOpacityEffect,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow,
    QMessageBox, QPlainTextEdit, QPushButton, QStackedWidget, QTableWidget,
    QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)

import adb_manager as adb

APP_NAME = "frotta ads pro"
INSTALL_EXTS = {".apk", ".xapk", ".apks", ".apkm", ".zip"}

# ----------------------------------------------------------------------------
# الترجمة
# ----------------------------------------------------------------------------
TR: Dict[str, Dict[str, str]] = {
    "ar": {
        "dev_name": "أحمد عمر الخيامي (أبو عمر)",
        "tab_installed": "التطبيقات المثبتة", "tab_system": "تطبيقات النظام",
        "tab_ads": "إزالة الإعلانات", "tab_install": "تثبيت APK + APK+",
        "connect": "اتصال وتحديث", "lang": "EN", "about": "حول",
        "side_title": "الإجراءات", "selected": "المحدد: {n}",
        "side_freeze": "تجميد المحدد", "side_unfreeze": "فك التجميد",
        "side_blocklist": "قائمة الحظر", "side_block_net": "منع الإنترنت",
        "side_allow_net": "السماح بالإنترنت",
        "search": "ابحث بالاسم أو package name...",
        "count": "{shown} / {total} تطبيق",
        "icons_progress": "جارٍ تحميل الأيقونات {done}/{total}",
        "loading": "جارٍ تحميل التطبيقات...", "no_apps": "لا توجد تطبيقات",
        "freeze": "تجميد", "unfreeze": "فك التجميد", "delete": "حذف التطبيق",
        "tag_frozen": "مجمّد", "tag_net": "بدون إنترنت",
        "st_connected": "متصل عبر {conn} | {model}",
        "st_none": "لا يوجد جهاز متصل",
        "st_unauth": "الجهاز غير مصرّح — فعّل السماح بتصحيح USB على الهاتف",
        "st_offline": "الجهاز غير متصل (offline)",
        "no_device": "وصّل جهاز أندرويد وفعّل تصحيح USB أولاً.",
        "select_first": "حدد تطبيقاً واحداً على الأقل.",
        "busy": "توجد عملية قيد التنفيذ، انتظر حتى تنتهي.",
        "confirm_title": "تأكيد",
        "confirm_delete": "سيتم حذف {n} تطبيق للمستخدم 0:\n{names}\n\nمتابعة؟",
        "confirm_freeze": "سيتم تجميد {n} تطبيق:\n{names}\n\nمتابعة؟",
        "confirm_sys": "\n\n⚠ تحتوي القائمة تطبيقات نظام؛ تجميدها أو حذفها قد يعطّل الجهاز.",
        "done": "{ok} نجح، {fail} فشل",
        "load_failed": "تعذّر جلب الحزم: {e}",
        "parser_warn": "تعذّر تحميل محلل APK (الأسماء/الأيقونات): {e}",
        "ads_title": "مراقبة الإعلانات والنشاط المشبوه",
        "ads_start": "بدء المراقبة", "ads_stop": "إيقاف المراقبة",
        "ads_idle": "المراقبة متوقفة — اضغط «بدء المراقبة» لفحص الجهاز",
        "ads_running": "جارٍ الفحص كل 6 ثوانٍ...",
        "ads_fg": "التطبيق الأمامي: {pkg}",
        "ads_none": "لا توجد تطبيقات مشبوهة حالياً",
        "ads_cols": "التطبيق|التصنيف|السبب|إجراءات",
        "stat_susp": "مشبوه: {n}", "stat_watch": "مراقبة: {n}",
        "lvl_suspicious": "مشبوه", "lvl_watch": "مراقبة",
        "force_stop": "إيقاف إجباري",
        "r_overlay_bg": "نافذة تراكب فوق التطبيقات وهو في الخلفية",
        "r_overlay_fg": "يستخدم نافذة تراكب",
        "r_ad_activity": "شاشة إعلان: {x}", "r_ad_service": "خدمة إعلانية: {x}",
        "r_fg_service": "خدمة أمامية بالخلفية: {x}", "r_many_services": "{x} خدمات تعمل بالخلفية",
        "drop_here": "اسحب وأفلت ملفات التثبيت هنا", "drop_sub": "APK • XAPK • APKS • APKM",
        "choose": "اختيار ملفات", "install_btn": "تثبيت", "clear": "مسح القائمة",
        "st_wait": "بانتظار", "st_run": "جارٍ التثبيت...", "st_ok": "تم", "st_fail": "فشل",
        "log": "السجل", "pick_title": "اختر ملفات التثبيت",
        "about_title": "حول frotta ads pro", "about_dev": "المطوّر",
        "about_desc": "أداة لإدارة تطبيقات أندرويد عبر ADB: تجميد، حذف، منع الإنترنت، "
                      "تثبيت APK/XAPK/APKS، وكشف الإعلانات والنشاط المشبوه.",
        "close": "إغلاق",
        "bl_title": "قائمة الحظر", "bl_frozen": "مجمّد", "bl_net": "بدون إنترنت",
        "bl_unfreeze_sel": "فك تجميد المحدد", "bl_allow_sel": "السماح بالإنترنت للمحدد",
        "bl_reapply": "إعادة تطبيق منع الإنترنت", "bl_empty": "القائمة فارغة",
    },
    "en": {
        "dev_name": "Ahmed Omar Al-Khayami (Abu Omar)",
        "tab_installed": "Installed Apps", "tab_system": "System Apps",
        "tab_ads": "Ad Removal", "tab_install": "Install APK + APK+",
        "connect": "Connect & Refresh", "lang": "العربية", "about": "About",
        "side_title": "Actions", "selected": "Selected: {n}",
        "side_freeze": "Freeze Selected", "side_unfreeze": "Unfreeze",
        "side_blocklist": "Blocklist", "side_block_net": "Block Internet",
        "side_allow_net": "Allow Internet",
        "search": "Search by name or package name...",
        "count": "{shown} / {total} apps",
        "icons_progress": "Loading icons {done}/{total}",
        "loading": "Loading apps...", "no_apps": "No apps found",
        "freeze": "Freeze", "unfreeze": "Unfreeze", "delete": "Uninstall",
        "tag_frozen": "Frozen", "tag_net": "No internet",
        "st_connected": "Connected via {conn} | {model}",
        "st_none": "No device connected",
        "st_unauth": "Device unauthorized — allow USB debugging on the phone",
        "st_offline": "Device offline",
        "no_device": "Connect an Android device and enable USB debugging first.",
        "select_first": "Select at least one app.",
        "busy": "An operation is in progress, please wait.",
        "confirm_title": "Confirm",
        "confirm_delete": "Uninstall {n} app(s) for user 0:\n{names}\n\nContinue?",
        "confirm_freeze": "Freeze {n} app(s):\n{names}\n\nContinue?",
        "confirm_sys": "\n\n⚠ The list contains system apps; freezing or removing them may break the device.",
        "done": "{ok} succeeded, {fail} failed",
        "load_failed": "Failed to load packages: {e}",
        "parser_warn": "APK parser unavailable (names/icons): {e}",
        "ads_title": "Ads & suspicious activity monitor",
        "ads_start": "Start monitoring", "ads_stop": "Stop monitoring",
        "ads_idle": "Monitoring stopped — press Start to scan the device",
        "ads_running": "Scanning every 6 seconds...",
        "ads_fg": "Foreground app: {pkg}",
        "ads_none": "No suspicious apps right now",
        "ads_cols": "App|Level|Reason|Actions",
        "stat_susp": "Suspicious: {n}", "stat_watch": "Watch: {n}",
        "lvl_suspicious": "Suspicious", "lvl_watch": "Watch",
        "force_stop": "Force stop",
        "r_overlay_bg": "Overlay window drawn from the background",
        "r_overlay_fg": "Uses an overlay window",
        "r_ad_activity": "Ad screen: {x}", "r_ad_service": "Ad service: {x}",
        "r_fg_service": "Foreground service in background: {x}", "r_many_services": "{x} background services",
        "drop_here": "Drag & drop install files here", "drop_sub": "APK • XAPK • APKS • APKM",
        "choose": "Choose files", "install_btn": "Install", "clear": "Clear list",
        "st_wait": "Waiting", "st_run": "Installing...", "st_ok": "Done", "st_fail": "Failed",
        "log": "Log", "pick_title": "Select install files",
        "about_title": "About frotta ads pro", "about_dev": "Developer",
        "about_desc": "Manage Android apps over ADB: freeze, uninstall, block internet, "
                      "install APK/XAPK/APKS, and detect ads & suspicious activity.",
        "close": "Close",
        "bl_title": "Blocklist", "bl_frozen": "Frozen", "bl_net": "No internet",
        "bl_unfreeze_sel": "Unfreeze selected", "bl_allow_sel": "Allow internet for selected",
        "bl_reapply": "Re-apply internet block", "bl_empty": "List is empty",
    },
}

# ----------------------------------------------------------------------------
# الأنماط (QSS)
# ----------------------------------------------------------------------------
QSS = """
* { font-family: 'Segoe UI Variable', 'Segoe UI', 'Tahoma', sans-serif; font-size: 13px; color: #E8E8F3; }
QMainWindow, QDialog, QMessageBox { background: #12131C; }
QToolTip { background: #232437; color: white; border: 1px solid #8B5CF6; padding: 4px 8px; }

QFrame#topbar { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #17142A, stop:1 #14151F);
                border-bottom: 1px solid #26273A; }
QFrame#sidebar { background: #151620; border-right: 1px solid #26273A; }
QFrame#bottombar { background: #151620; border-top: 1px solid #26273A; }
QFrame#card { background: #181925; border: 1px solid #26273A; border-radius: 14px; }

QLabel#logoA { font-size: 21px; font-weight: 800; color: #FFFFFF; }
QLabel#logoB { font-size: 21px; font-weight: 800; color: #A78BFA; }
QLabel#h1 { font-size: 15px; font-weight: 700; }
QLabel#sideTitle { font-size: 11px; font-weight: 700; color: #7C7E96; letter-spacing: 1px; }
QLabel#muted, QLabel#appPkg { color: #8A8CA5; font-size: 11px; }
QLabel#appName { font-size: 14px; font-weight: 600; }
QLabel#statusChip { background: #1B1C2A; border: 1px solid #2A2B40; border-radius: 12px; padding: 4px 12px; }
QLabel#chipBlue, QLabel#chipAmber, QLabel#chipRed, QLabel#chipGreen {
    border-radius: 9px; padding: 2px 10px; font-size: 11px; font-weight: 700; }
QLabel#chipBlue { background: rgba(96,165,250,0.14); color: #93C5FD; border: 1px solid rgba(96,165,250,0.35); }
QLabel#chipAmber { background: rgba(245,158,11,0.14); color: #FCD34D; border: 1px solid rgba(245,158,11,0.35); }
QLabel#chipRed { background: rgba(239,68,68,0.14); color: #FCA5A5; border: 1px solid rgba(239,68,68,0.40); }
QLabel#chipGreen { background: rgba(34,197,94,0.14); color: #86EFAC; border: 1px solid rgba(34,197,94,0.35); }

QPushButton { background: #1E1F31; border: 1px solid #2E2F48; border-radius: 10px; padding: 8px 16px; font-weight: 600; }
QPushButton:hover { background: #28294A; border-color: #8B5CF6; }
QPushButton:pressed { background: #31325A; }
QPushButton:disabled { color: #5A5C74; background: #181925; border-color: #22233A; }
QPushButton#primary { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #8B5CF6, stop:1 #6D28D9);
                      border: 1px solid #8B5CF6; color: white; }
QPushButton#primary:hover { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #A78BFA, stop:1 #7C3AED); }
QPushButton#side { text-align: center; padding: 11px 12px; background: #1B1C2C; }
QPushButton#sideDanger { padding: 11px 12px; background: rgba(239,68,68,0.10);
                         border: 1px solid rgba(239,68,68,0.35); color: #FCA5A5; }
QPushButton#sideDanger:hover { background: rgba(239,68,68,0.22); border-color: #EF4444; }
QPushButton#rowbtn { background: #202133; border: 1px solid #2D2E45; border-radius: 9px; padding: 7px 14px; font-size: 12px; }
QPushButton#rowbtn:hover { border-color: #8B5CF6; background: #272842; }
QPushButton#rowdanger { background: rgba(239,68,68,0.10); border: 1px solid rgba(239,68,68,0.35);
                        color: #FCA5A5; border-radius: 9px; padding: 7px 14px; font-size: 12px; }
QPushButton#rowdanger:hover { background: rgba(239,68,68,0.22); border-color: #EF4444; }

QLineEdit { background: #181925; border: 1px solid #2A2B40; border-radius: 10px; padding: 9px 12px; }
QLineEdit:focus { border-color: #8B5CF6; background: #1B1C2C; }

QTabWidget::pane { border: none; }
QTabBar { background: transparent; }
QTabBar::tab { background: #181925; border: 1px solid #26273A; border-radius: 12px; padding: 10px 20px;
               margin: 10px 5px 6px 5px; color: #9A9CB5; font-weight: 700; min-width: 100px; }
QTabBar::tab:hover { border-color: #5B45B0; color: #FFFFFF; background: #1D1E30; }
QTabBar::tab:selected { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #8B5CF6, stop:1 #6D28D9);
                        border-color: #A78BFA; color: #FFFFFF; }

QListWidget#apps, QListWidget#plain { background: transparent; border: none; outline: none; }
QListWidget#apps::item { background: #181925; border: 1px solid #25263A; border-radius: 14px; margin: 3px 2px; }
QListWidget#apps::item:hover { background: #1C1D2E; border-color: #4B3B8F; }
QListWidget#apps::item:selected { background: #221E3B; border-color: #8B5CF6; }
QListWidget#plain::item { background: #181925; border: 1px solid #25263A; border-radius: 10px; margin: 2px; padding: 8px; }
QListWidget#plain::item:selected { background: #221E3B; border-color: #8B5CF6; }
QPlainTextEdit { background: #11121A; border: 1px solid #25263A; border-radius: 12px; padding: 8px;
                 font-family: Consolas, 'Courier New', monospace; font-size: 12px; color: #B8BAD0; }

QTableWidget { background: transparent; border: none; outline: none; }
QTableWidget::item { background: #181925; border-top: 1px solid #12131C; border-bottom: 1px solid #12131C; }
QTableWidget::item:selected { background: #221E3B; }
QHeaderView::section { background: transparent; color: #7C7E96; border: none; padding: 8px; font-weight: 700; }

QFrame#drop { border: 2px dashed #4B3B8F; border-radius: 16px; background: #161722; }
QFrame#drop[hover="true"] { border-color: #A78BFA; background: #1D1B30; }

QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: #34364F; border-radius: 5px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #5B45B0; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
"""

# ----------------------------------------------------------------------------
# أيقونات SVG ورسومات
# ----------------------------------------------------------------------------
_SVG = {
    "refresh": '<path d="M21 12a9 9 0 1 1-3-6.7"/><path d="M21 4v5h-5"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3a14 14 0 0 1 0 18a14 14 0 0 1 0-18"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 8h.01"/>',
    "snow": '<path d="M12 2v20"/><path d="M4.9 7l14.2 10"/><path d="M4.9 17L19.1 7"/>',
    "play": '<path d="M7 4l13 8-13 8z"/>',
    "stop": '<rect x="5" y="5" width="14" height="14" rx="2"/>',
    "shield": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>',
    "shield_alert": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M12 8v5"/><path d="M12 16h.01"/>',
    "wifi_off": '<path d="M2 8.8a15 15 0 0 1 4-2.6"/><path d="M22 8.8a15 15 0 0 0-9-3.7"/><path d="M5 12.9a10 10 0 0 1 5-2.7"/><path d="M19 12.9a10 10 0 0 0-2-1.4"/><path d="M8.5 16.4a5 5 0 0 1 7 0"/><path d="M12 20h.01"/><path d="M2 2l20 20"/>',
    "wifi": '<path d="M2 8.8a15 15 0 0 1 20 0"/><path d="M5 12.9a10 10 0 0 1 14 0"/><path d="M8.5 16.4a5 5 0 0 1 7 0"/><path d="M12 20h.01"/>',
    "trash": '<path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M6 6l1 14h10l1-14"/><path d="M10 10v6"/><path d="M14 10v6"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>',
    "download": '<path d="M12 3v12"/><path d="M7 10l5 5 5-5"/><path d="M4 21h16"/>',
    "folder": '<path d="M3 6a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "grid": '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
    "cpu": '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
    "package": '<path d="M21 8l-9-5-9 5v8l9 5 9-5z"/><path d="M3 8l9 5 9-5"/><path d="M12 13v8"/>',
    "power": '<path d="M12 2v10"/><path d="M18.4 6.6a9 9 0 1 1-12.8 0"/>',
}


@lru_cache(maxsize=None)
def svg_pixmap(name: str, color: str = "#C4B5FD", size: int = 18) -> QPixmap:
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" '
           f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{_SVG[name]}</svg>')
    scale = 2
    pm = QPixmap(size * scale, size * scale)
    pm.fill(Qt.transparent)
    r = QSvgRenderer(svg.encode("utf-8"))
    p = QPainter(pm)
    r.render(p)
    p.end()
    pm.setDevicePixelRatio(scale)
    return pm


def svg_icon(name: str, color: str = "#C4B5FD", size: int = 18) -> QIcon:
    return QIcon(svg_pixmap(name, color, size))


def pretty_name(pkg: str) -> str:
    return pkg.split(".")[-1].replace("_", " ").replace("-", " ").title() or pkg


def rounded_pixmap(pm: QPixmap, size: int, radius: int) -> QPixmap:
    out = QPixmap(size, size)
    out.fill(Qt.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    path = QPainterPath()
    path.addRoundedRect(0, 0, size, size, radius, radius)
    p.setClipPath(path)
    sc = pm.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    p.drawPixmap((size - sc.width()) // 2, (size - sc.height()) // 2, sc)
    p.end()
    return out


def placeholder(pkg: str, size: int = 48) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor.fromHsv(sum(ord(c) for c in pkg) % 360, 120, 160))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(0, 0, size, size, size * 0.26, size * 0.26)
    p.setPen(QColor("white"))
    f = QFont()
    f.setBold(True)
    f.setPixelSize(int(size * 0.45))
    p.setFont(f)
    p.drawText(pm.rect(), Qt.AlignCenter, (pretty_name(pkg)[:1] or "?").upper())
    p.end()
    return pm


def app_pixmap(pkg: str, path: str, size: int) -> QPixmap:
    pm = QPixmap(path) if path else QPixmap()
    if pm.isNull():
        return placeholder(pkg, size)
    return rounded_pixmap(pm, size, int(size * 0.26))


def logo_pixmap(size: int = 40) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    g = QLinearGradient(0, 0, size, size)
    g.setColorAt(0, QColor("#A78BFA"))
    g.setColorAt(1, QColor("#6D28D9"))
    p.setBrush(QBrush(g))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(0, 0, size, size, size * 0.3, size * 0.3)
    p.setPen(QColor("white"))
    f = QFont()
    f.setBold(True)
    f.setPixelSize(int(size * 0.58))
    p.setFont(f)
    p.drawText(pm.rect(), Qt.AlignCenter, "f")
    p.end()
    return pm


def chip(obj: str) -> QLabel:
    l = QLabel()
    l.setObjectName(obj)
    l.setAlignment(Qt.AlignCenter)
    return l


# ----------------------------------------------------------------------------
# صف تطبيق
# ----------------------------------------------------------------------------
class AppRow(QWidget):
    freeze_clicked = Signal(object)
    delete_clicked = Signal(object)

    def __init__(self, app: dict, tr: Callable[..., str]) -> None:
        super().__init__()
        self.tr_ = tr
        self.pkg = app["package"]
        self.disabled = bool(app.get("disabled"))
        self.net_blocked = False
        self.label = app.get("label") or ""

        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(12)
        self.icon = QLabel()
        self.icon.setFixedSize(48, 48)
        self.fx = QGraphicsOpacityEffect(self.icon)
        self.icon.setGraphicsEffect(self.fx)
        lay.addWidget(self.icon)

        col = QVBoxLayout()
        col.setSpacing(3)
        self.name = QLabel()
        self.name.setObjectName("appName")
        self.pk = QLabel(self.pkg)
        self.pk.setObjectName("appPkg")
        self.pk.setLayoutDirection(Qt.LeftToRight)
        self.pk.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        col.addWidget(self.name)
        col.addWidget(self.pk)
        lay.addLayout(col, 1)

        self.chip_frozen = chip("chipBlue")
        self.chip_net = chip("chipAmber")
        lay.addWidget(self.chip_frozen)
        lay.addWidget(self.chip_net)

        self.btn_freeze = QPushButton()
        self.btn_freeze.setObjectName("rowbtn")
        self.btn_freeze.setCursor(Qt.PointingHandCursor)
        self.btn_del = QPushButton()
        self.btn_del.setObjectName("rowdanger")
        self.btn_del.setCursor(Qt.PointingHandCursor)
        self.btn_del.setIcon(svg_icon("trash", "#FCA5A5", 15))
        lay.addWidget(self.btn_freeze)
        lay.addWidget(self.btn_del)
        self.btn_freeze.clicked.connect(lambda: self.freeze_clicked.emit(self))
        self.btn_del.clicked.connect(lambda: self.delete_clicked.emit(self))

        self.set_icon(app.get("icon", ""))
        self.refresh()

    def set_icon(self, path: str) -> None:
        self.icon.setPixmap(app_pixmap(self.pkg, path, 48))

    def set_meta(self, label: str, icon: str) -> None:
        if label:
            self.label = label
        if icon:
            self.set_icon(icon)
        self.refresh()

    def set_disabled(self, v: bool) -> None:
        self.disabled = v
        self.refresh()

    def set_net(self, v: bool) -> None:
        self.net_blocked = v
        self.refresh()

    def refresh(self) -> None:
        self.name.setText(self.label or pretty_name(self.pkg))
        self.name.setStyleSheet("color:#7C7E96;" if self.disabled else "")
        self.fx.setOpacity(0.45 if self.disabled else 1.0)
        self.btn_freeze.setText(self.tr_("unfreeze" if self.disabled else "freeze"))
        self.btn_freeze.setIcon(svg_icon("play" if self.disabled else "snow", "#93C5FD", 15))
        self.btn_del.setText(self.tr_("delete"))
        self.chip_frozen.setText(self.tr_("tag_frozen"))
        self.chip_frozen.setVisible(self.disabled)
        self.chip_net.setText(self.tr_("tag_net"))
        self.chip_net.setVisible(self.net_blocked)


# ----------------------------------------------------------------------------
# صفحة قائمة التطبيقات
# ----------------------------------------------------------------------------
class AppListPage(QWidget):
    row_action = Signal(str, str)  # action, pkg
    selection_changed = Signal()
    count_changed = Signal()

    def __init__(self, tr: Callable[..., str]) -> None:
        super().__init__()
        self.tr_ = tr
        self.rows: Dict[str, AppRow] = {}
        self.items: Dict[str, QListWidgetItem] = {}
        self._msg_key = "loading"

        v = QVBoxLayout(self)
        v.setContentsMargins(4, 4, 4, 4)
        v.setSpacing(10)
        top = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.addAction(svg_icon("search", "#8A8CA5", 16), QLineEdit.LeadingPosition)
        self.search.textChanged.connect(self.apply_filter)
        self.progress = QLabel()
        self.progress.setObjectName("chipBlue")
        self.progress.hide()
        self.counter = QLabel()
        self.counter.setObjectName("statusChip")
        top.addWidget(self.search, 1)
        top.addWidget(self.progress)
        top.addWidget(self.counter)
        v.addLayout(top)

        self.stack = QStackedWidget()
        self.list = QListWidget()
        self.list.setObjectName("apps")
        self.list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.list.itemSelectionChanged.connect(self.selection_changed.emit)
        self.msg = QLabel()
        self.msg.setAlignment(Qt.AlignCenter)
        self.msg.setStyleSheet("color:#8A8CA5;font-size:15px;")
        self.stack.addWidget(self.list)
        self.stack.addWidget(self.msg)
        v.addWidget(self.stack, 1)
        self._last_progress = (0, 0)
        self.retranslate()

    def retranslate(self) -> None:
        self.search.setPlaceholderText(self.tr_("search"))
        for r in self.rows.values():
            r.refresh()
        if self.stack.currentIndex() == 1:
            self.msg.setText(self.tr_(self._msg_key))
        self.set_progress(*self._last_progress)
        self.update_counter()

    def show_message(self, key: str) -> None:
        self._msg_key = key
        self.msg.setText(self.tr_(key))
        self.stack.setCurrentIndex(1)

    def set_progress(self, done: int, total: int) -> None:
        self._last_progress = (done, total)
        if total and done < total:
            self.progress.setText(self.tr_("icons_progress", done=done, total=total))
            self.progress.show()
        else:
            self.progress.hide()

    def set_packages(self, apps: List[dict], net_blocked: Set[str]) -> None:
        self.list.setUpdatesEnabled(False)
        self.list.clear()
        self.rows.clear()
        self.items.clear()
        for app in apps:
            row = AppRow(app, self.tr_)
            row.set_net(app["package"] in net_blocked)
            row.freeze_clicked.connect(
                lambda r: self.row_action.emit("unfreeze" if r.disabled else "freeze", r.pkg))
            row.delete_clicked.connect(lambda r: self.row_action.emit("delete", r.pkg))
            item = QListWidgetItem(self.list)
            item.setData(Qt.UserRole, app["package"])
            item.setSizeHint(QSize(0, 74))
            self.list.setItemWidget(item, row)
            self.rows[app["package"]] = row
            self.items[app["package"]] = item
        self.list.setUpdatesEnabled(True)
        if apps:
            self.stack.setCurrentIndex(0)
        else:
            self.show_message("no_apps")
        self.apply_filter()

    def clear(self) -> None:
        self.list.clear()
        self.rows.clear()
        self.items.clear()
        self.set_progress(0, 0)
        self.update_counter()

    def packages(self) -> Set[str]:
        return set(self.rows)

    def update_meta(self, pkg: str, label: str, icon: str) -> None:
        row = self.rows.get(pkg)
        if row:
            row.set_meta(label, icon)
            if self.search.text().strip():
                self.apply_filter()

    def set_disabled(self, pkg: str, v: bool) -> None:
        if pkg in self.rows:
            self.rows[pkg].set_disabled(v)

    def set_net(self, pkg: str, v: bool) -> None:
        if pkg in self.rows:
            self.rows[pkg].set_net(v)

    def remove(self, pkg: str) -> None:
        item = self.items.pop(pkg, None)
        self.rows.pop(pkg, None)
        if item is not None:
            self.list.takeItem(self.list.row(item))
        self.update_counter()

    def selected_packages(self) -> List[str]:
        return [i.data(Qt.UserRole) for i in self.list.selectedItems()]

    def apply_filter(self) -> None:
        q = self.search.text().strip().lower()
        for pkg, item in self.items.items():
            row = self.rows[pkg]
            hit = not q or q in pkg.lower() or q in (row.label or pretty_name(pkg)).lower()
            item.setHidden(not hit)
        self.update_counter()

    def update_counter(self) -> None:
        shown = sum(1 for i in self.items.values() if not i.isHidden())
        self.counter.setText(self.tr_("count", shown=shown, total=len(self.items)))
        self.count_changed.emit()


# ----------------------------------------------------------------------------
# صفحة إزالة الإعلانات
# ----------------------------------------------------------------------------
class AdsPage(QWidget):
    toggle_monitor = Signal()
    action = Signal(str, str)
    selection_changed = Signal()

    def __init__(self, tr: Callable[..., str], label_of: Callable[[str], str],
                 icon_of: Callable[[str], str]) -> None:
        super().__init__()
        self.tr_, self.label_of, self.icon_of = tr, label_of, icon_of
        self.running = False
        self.last = ([], "")

        v = QVBoxLayout(self)
        v.setContentsMargins(4, 4, 4, 4)
        v.setSpacing(12)

        card = QFrame()
        card.setObjectName("card")
        h = QHBoxLayout(card)
        h.setContentsMargins(18, 14, 18, 14)
        h.setSpacing(14)
        ico = QLabel()
        ico.setPixmap(svg_pixmap("shield_alert", "#A78BFA", 36))
        h.addWidget(ico)
        col = QVBoxLayout()
        col.setSpacing(3)
        self.title = QLabel()
        self.title.setObjectName("h1")
        self.status = QLabel()
        self.status.setObjectName("muted")
        self.fg = QLabel()
        self.fg.setObjectName("muted")
        self.fg.setLayoutDirection(Qt.LeftToRight)
        self.fg.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        col.addWidget(self.title)
        col.addWidget(self.status)
        col.addWidget(self.fg)
        h.addLayout(col, 1)
        self.chip_susp = chip("chipRed")
        self.chip_watch = chip("chipAmber")
        h.addWidget(self.chip_susp)
        h.addWidget(self.chip_watch)
        self.btn = QPushButton()
        self.btn.setObjectName("primary")
        self.btn.setMinimumHeight(40)
        self.btn.setCursor(Qt.PointingHandCursor)
        self.btn.clicked.connect(self.toggle_monitor.emit)
        h.addWidget(self.btn)
        v.addWidget(card)

        self.table = QTableWidget(0, 4)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.itemSelectionChanged.connect(self.selection_changed.emit)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.Stretch)
        hh.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        v.addWidget(self.table, 1)
        self.empty = QLabel()
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setStyleSheet("color:#8A8CA5;font-size:14px;padding:18px;")
        v.addWidget(self.empty)
        self.retranslate()

    def retranslate(self) -> None:
        self.title.setText(self.tr_("ads_title"))
        self.btn.setText(self.tr_("ads_stop" if self.running else "ads_start"))
        self.btn.setIcon(svg_icon("stop" if self.running else "play", "#FFFFFF", 16))
        self.status.setText(self.tr_("ads_running" if self.running else "ads_idle"))
        self.table.setHorizontalHeaderLabels(self.tr_("ads_cols").split("|"))
        self.show_results(*self.last)

    def set_running(self, v: bool) -> None:
        self.running = v
        if not v:
            self.last = ([], "")
        self.retranslate()

    def selected_packages(self) -> List[str]:
        rows = {i.row() for i in self.table.selectedItems()}
        out = []
        for r in sorted(rows):
            it = self.table.item(r, 0)
            if it:
                out.append(it.data(Qt.UserRole))
        return out

    def remove(self, pkg: str) -> None:
        res = [r for r in self.last[0] if r["package"] != pkg]
        self.last = (res, self.last[1])
        self.show_results(*self.last)

    def show_results(self, results: list, fg: str) -> None:
        self.last = (results, fg)
        keep = set(self.selected_packages())
        self.fg.setText(self.tr_("ads_fg", pkg=fg) if fg and self.running else "")
        n_susp = sum(1 for r in results if r["level"] == "suspicious")
        self.chip_susp.setText(self.tr_("stat_susp", n=n_susp))
        self.chip_watch.setText(self.tr_("stat_watch", n=len(results) - n_susp))
        self.chip_susp.setVisible(self.running)
        self.chip_watch.setVisible(self.running)
        self.table.setRowCount(0)
        self.empty.setText(self.tr_("ads_none") if self.running and not results else "")
        for res in results:
            pkg = res["package"]
            r = self.table.rowCount()
            self.table.insertRow(r)
            n_reasons = max(1, len(res["reasons"]))
            self.table.setRowHeight(r, max(64, 20 * n_reasons + 22))
            key = QTableWidgetItem("")
            key.setData(Qt.UserRole, pkg)
            self.table.setItem(r, 0, key)
            self.table.setItem(r, 1, QTableWidgetItem(""))
            self.table.setItem(r, 2, QTableWidgetItem(""))
            self.table.setItem(r, 3, QTableWidgetItem(""))
            self.table.setCellWidget(r, 0, self._name_cell(pkg))
            self.table.setCellWidget(r, 1, self._level_cell(res["level"]))
            self.table.setCellWidget(r, 2, self._reason_cell(res["reasons"]))
            self.table.setCellWidget(r, 3, self._actions(pkg))
            if pkg in keep:
                self.table.selectRow(r)

    def _name_cell(self, pkg: str) -> QWidget:
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(12, 4, 8, 4)
        h.setSpacing(10)
        ic = QLabel()
        ic.setFixedSize(40, 40)
        ic.setPixmap(app_pixmap(pkg, self.icon_of(pkg), 40))
        h.addWidget(ic)
        col = QVBoxLayout()
        col.setSpacing(2)
        n = QLabel(self.label_of(pkg))
        n.setObjectName("appName")
        p = QLabel(pkg)
        p.setObjectName("appPkg")
        p.setLayoutDirection(Qt.LeftToRight)
        p.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        col.addWidget(n)
        col.addWidget(p)
        h.addLayout(col, 1)
        return w

    def _level_cell(self, level: str) -> QWidget:
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(6, 0, 6, 0)
        c = chip("chipRed" if level == "suspicious" else "chipAmber")
        c.setText(self.tr_("lvl_" + level))
        h.addWidget(c, 0, Qt.AlignCenter)
        return w

    def _reason_cell(self, reasons: list) -> QWidget:
        l = QLabel("\n".join("• " + self.tr_("r_" + c, x=a) for c, a in reasons))
        l.setWordWrap(True)
        l.setStyleSheet("color:#C9CADB;padding:4px 8px;")
        return l

    def _actions(self, pkg: str) -> QWidget:
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(6, 4, 10, 4)
        h.setSpacing(6)
        for act, key, obj, icon, col in (
            ("force_stop", "force_stop", "rowbtn", "power", "#C4B5FD"),
            ("freeze", "freeze", "rowbtn", "snow", "#93C5FD"),
            ("delete", "delete", "rowdanger", "trash", "#FCA5A5"),
        ):
            b = QPushButton(self.tr_(key))
            b.setObjectName(obj)
            b.setIcon(svg_icon(icon, col, 15))
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(functools.partial(self.action.emit, act, pkg))
            h.addWidget(b)
        return w


# ----------------------------------------------------------------------------
# صفحة التثبيت
# ----------------------------------------------------------------------------
class DropZone(QFrame):
    files_dropped = Signal(list)

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("drop")
        self.setAcceptDrops(True)
        self.setMinimumHeight(150)
        v = QVBoxLayout(self)
        v.setAlignment(Qt.AlignCenter)
        v.setSpacing(6)
        self.ico = QLabel()
        self.ico.setPixmap(svg_pixmap("download", "#A78BFA", 44))
        self.ico.setAlignment(Qt.AlignCenter)
        self.label = QLabel()
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setStyleSheet("font-size:16px;font-weight:700;color:#DDD6FE;")
        self.sub = QLabel()
        self.sub.setAlignment(Qt.AlignCenter)
        self.sub.setObjectName("muted")
        v.addWidget(self.ico)
        v.addWidget(self.label)
        v.addWidget(self.sub)

    def _hover(self, on: bool) -> None:
        self.setProperty("hover", "true" if on else "false")
        self.style().unpolish(self)
        self.style().polish(self)

    def dragEnterEvent(self, e) -> None:  # noqa: N802
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
            self._hover(True)

    def dragLeaveEvent(self, e) -> None:  # noqa: N802
        self._hover(False)

    def dropEvent(self, e) -> None:  # noqa: N802
        self._hover(False)
        files = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if files:
            self.files_dropped.emit(files)
            e.acceptProposedAction()


class InstallPage(QWidget):
    install_requested = Signal(list)

    def __init__(self, tr: Callable[..., str]) -> None:
        super().__init__()
        self.tr_ = tr
        self.files: List[str] = []
        self.status: Dict[str, str] = {}
        v = QVBoxLayout(self)
        v.setContentsMargins(4, 4, 4, 4)
        v.setSpacing(12)
        self.drop = DropZone()
        self.drop.files_dropped.connect(self.add_files)
        v.addWidget(self.drop)
        row = QHBoxLayout()
        self.btn_pick = QPushButton()
        self.btn_pick.setIcon(svg_icon("folder", "#C4B5FD", 16))
        self.btn_pick.clicked.connect(self.pick)
        self.btn_install = QPushButton()
        self.btn_install.setObjectName("primary")
        self.btn_install.setIcon(svg_icon("package", "#FFFFFF", 16))
        self.btn_install.clicked.connect(lambda: self.install_requested.emit(list(self.files)))
        self.btn_clear = QPushButton()
        self.btn_clear.setIcon(svg_icon("trash", "#C4B5FD", 16))
        self.btn_clear.clicked.connect(self.clear)
        for b in (self.btn_pick, self.btn_install, self.btn_clear):
            b.setMinimumHeight(40)
            b.setCursor(Qt.PointingHandCursor)
            row.addWidget(b)
        row.addStretch(1)
        v.addLayout(row)
        self.list = QListWidget()
        self.list.setObjectName("plain")
        v.addWidget(self.list, 2)
        self.log_title = QLabel()
        self.log_title.setObjectName("muted")
        v.addWidget(self.log_title)
        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setLayoutDirection(Qt.LeftToRight)
        v.addWidget(self.log_box, 2)
        self.retranslate()

    def retranslate(self) -> None:
        self.drop.label.setText(self.tr_("drop_here"))
        self.drop.sub.setText(self.tr_("drop_sub"))
        self.btn_pick.setText(self.tr_("choose"))
        self.btn_install.setText(self.tr_("install_btn"))
        self.btn_clear.setText(self.tr_("clear"))
        self.log_title.setText(self.tr_("log"))
        self.render()

    def pick(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self, self.tr_("pick_title"), "", "Android (*.apk *.xapk *.apks *.apkm *.zip)")
        self.add_files(files)

    def add_files(self, files: List[str]) -> None:
        for f in files:
            if Path(f).suffix.lower() in INSTALL_EXTS and f not in self.files:
                self.files.append(f)
                self.status[f] = "wait"
        self.render()

    def clear(self) -> None:
        self.files.clear()
        self.status.clear()
        self.render()

    def set_status(self, f: str, st: str) -> None:
        self.status[f] = st
        self.render()

    def set_busy(self, busy: bool) -> None:
        for b in (self.btn_install, self.btn_pick, self.btn_clear):
            b.setEnabled(not busy)

    def log(self, text: str) -> None:
        self.log_box.appendPlainText(text)

    def render(self) -> None:
        self.list.clear()
        colors = {"wait": "#8A8CA5", "run": "#A78BFA", "ok": "#22C55E", "fail": "#EF4444"}
        for f in self.files:
            st = self.status.get(f, "wait")
            it = QListWidgetItem(f"{Path(f).name}   —   {self.tr_('st_' + st)}")
            it.setForeground(QBrush(QColor(colors[st])))
            it.setToolTip(f)
            self.list.addItem(it)


# ----------------------------------------------------------------------------
# نوافذ حوار
# ----------------------------------------------------------------------------
class AboutDialog(QDialog):
    def __init__(self, parent, tr: Callable[..., str]) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("about_title"))
        self.setLayoutDirection(Qt.RightToLeft)
        self.setMinimumWidth(440)
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 28, 28, 22)
        v.setSpacing(12)
        mark = QLabel()
        mark.setPixmap(logo_pixmap(72))
        mark.setAlignment(Qt.AlignCenter)
        v.addWidget(mark)
        logo = QLabel('frotta <span style="color:#A78BFA">ads pro</span>')
        logo.setAlignment(Qt.AlignCenter)
        logo.setStyleSheet("font-size:26px;font-weight:800;")
        v.addWidget(logo)
        d = QLabel(tr("about_desc"))
        d.setWordWrap(True)
        d.setAlignment(Qt.AlignCenter)
        d.setStyleSheet("color:#B8BAD0;")
        v.addWidget(d)
        card = QFrame()
        card.setObjectName("card")
        cv = QVBoxLayout(card)
        cv.setContentsMargins(16, 12, 16, 12)
        cap = QLabel(tr("about_dev"))
        cap.setObjectName("muted")
        cap.setAlignment(Qt.AlignCenter)
        name = QLabel(tr("dev_name"))
        name.setAlignment(Qt.AlignCenter)
        name.setStyleSheet("font-size:18px;font-weight:800;color:#C4B5FD;")
        cv.addWidget(cap)
        cv.addWidget(name)
        v.addWidget(card)
        b = QPushButton(tr("close"))
        b.setObjectName("primary")
        b.setMinimumHeight(40)
        b.clicked.connect(self.accept)
        v.addWidget(b)


class BlocklistDialog(QDialog):
    def __init__(self, win: "MainWindow") -> None:
        super().__init__(win)
        self.win = win
        self.setLayoutDirection(Qt.RightToLeft)
        self.resize(600, 540)
        v = QVBoxLayout(self)
        v.setContentsMargins(16, 16, 16, 16)
        v.setSpacing(10)
        self.list = QListWidget()
        self.list.setObjectName("plain")
        self.list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        v.addWidget(self.list, 1)
        self.empty = QLabel()
        self.empty.setObjectName("muted")
        self.empty.setAlignment(Qt.AlignCenter)
        v.addWidget(self.empty)
        row = QHBoxLayout()
        self.b_unf = QPushButton()
        self.b_allow = QPushButton()
        self.b_reapply = QPushButton()
        self.b_close = QPushButton()
        self.b_close.setObjectName("primary")
        for b in (self.b_unf, self.b_allow, self.b_reapply, self.b_close):
            b.setMinimumHeight(38)
            row.addWidget(b)
        v.addLayout(row)
        self.b_unf.clicked.connect(lambda: self._act("unfreeze", "frozen"))
        self.b_allow.clicked.connect(lambda: self._act("allow_net", "net"))
        self.b_reapply.clicked.connect(
            lambda: self.win.run_batch("block_net", sorted(self.win.netblocked)))
        self.b_close.clicked.connect(self.accept)
        self.retranslate()
        self.reload()

    def retranslate(self) -> None:
        t = self.win.tr
        self.setWindowTitle(t("bl_title"))
        self.b_unf.setText(t("bl_unfreeze_sel"))
        self.b_allow.setText(t("bl_allow_sel"))
        self.b_reapply.setText(t("bl_reapply"))
        self.b_close.setText(t("close"))

    def _act(self, action: str, kind: str) -> None:
        pkgs = [i.data(Qt.UserRole)[1] for i in self.list.selectedItems()
                if i.data(Qt.UserRole)[0] == kind]
        self.win.run_batch(action, pkgs)

    def reload(self) -> None:
        if not self.win.serial:
            self.list.clear()
            return
        w = adb.FuncWorker(adb.list_disabled, self.win.serial)
        w.done.connect(self._fill)
        self.win.keep(w)
        w.start()

    def _fill(self, frozen: list) -> None:
        t = self.win.tr
        self.list.clear()
        for pkg in sorted(frozen):
            it = QListWidgetItem(f"[{t('bl_frozen')}]  {self.win.label_of(pkg)}  —  {pkg}")
            it.setData(Qt.UserRole, ("frozen", pkg))
            self.list.addItem(it)
        for pkg in sorted(self.win.netblocked):
            it = QListWidgetItem(f"[{t('bl_net')}]  {self.win.label_of(pkg)}  —  {pkg}")
            it.setData(Qt.UserRole, ("net", pkg))
            self.list.addItem(it)
        self.empty.setText(t("bl_empty") if self.list.count() == 0 else "")


# ----------------------------------------------------------------------------
# النافذة الرئيسية
# ----------------------------------------------------------------------------
class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.settings = QSettings("frotta", "frotta ads pro")
        self.lang = self.settings.value("lang", "ar")
        if self.lang not in TR:
            self.lang = "ar"
        self.cache = adb.AppCache()
        self.serial: Optional[str] = None
        self.device: Optional[dict] = None
        self.conn_state = "none"
        self.labels: Dict[str, str] = {}
        self.icons: Dict[str, str] = {}
        self.netblocked: Set[str] = set()
        self.loaders: Dict[str, Optional[adb.PackageLoader]] = {"user": None, "system": None}
        self.loaded = {"user": False, "system": False}
        self._workers: Set = set()
        self._batch: Optional[adb.BatchWorker] = None
        self._stats = {"ok": 0, "fail": 0, "first": ""}
        self.monitor: Optional[adb.AdsMonitor] = None
        self.install_worker: Optional[adb.InstallWorker] = None
        self.block_dlg: Optional[BlocklistDialog] = None
        self._force_reload = False

        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(logo_pixmap(64)))
        self.resize(1240, 780)
        self.setMinimumSize(980, 620)
        self.setAcceptDrops(True)
        self._build_ui()
        self.msg_timer = QTimer(self)
        self.msg_timer.setSingleShot(True)
        self.msg_timer.timeout.connect(lambda: self.msg_label.setText(""))
        self.retranslate()
        self._show_idle_messages()

        self.watcher = adb.DeviceWatcher()
        self.watcher.devices_changed.connect(self.on_devices)
        self.watcher.start()

        err = adb.parser_status()
        if err:
            QTimer.singleShot(900, lambda: self.say(self.tr("parser_warn", e=err[:100])))

    # --- أدوات ---------------------------------------------------------
    def tr(self, key: str, **kw) -> str:  # type: ignore[override]
        s = TR[self.lang].get(key, key)
        return s.format(**kw) if kw else s

    def label_of(self, pkg: str) -> str:
        return self.labels.get(pkg) or pretty_name(pkg)

    def icon_of(self, pkg: str) -> str:
        return self.icons.get(pkg, "")

    def keep(self, w) -> None:
        self._workers.add(w)
        w.finished.connect(lambda w=w: (self._workers.discard(w), w.deleteLater()))

    def say(self, text: str) -> None:
        self.msg_label.setText(text)
        self.msg_timer.start(9000)

    # --- بناء الواجهة --------------------------------------------------
    def _build_ui(self) -> None:
        central = QWidget()
        central.setLayoutDirection(Qt.RightToLeft)
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # الشريط العلوي: الشعار يميناً، الأزرار يساراً
        top = QFrame()
        top.setObjectName("topbar")
        th = QHBoxLayout(top)
        th.setContentsMargins(18, 10, 18, 10)
        th.setSpacing(10)
        mark = QLabel()
        mark.setPixmap(logo_pixmap(38))
        th.addWidget(mark)
        la = QLabel("frotta")
        la.setObjectName("logoA")
        lb = QLabel("ads pro")
        lb.setObjectName("logoB")
        for l in (la, lb):
            l.setLayoutDirection(Qt.LeftToRight)
        name_box = QHBoxLayout()
        name_box.setSpacing(6)
        name_box.addWidget(la)
        name_box.addWidget(lb)
        th.addLayout(name_box)
        th.addStretch(1)
        self.btn_connect = QPushButton()
        self.btn_connect.setObjectName("primary")
        self.btn_connect.setIcon(svg_icon("refresh", "#FFFFFF", 16))
        self.btn_connect.clicked.connect(self.on_connect_clicked)
        self.btn_lang = QPushButton()
        self.btn_lang.setIcon(svg_icon("globe", "#C4B5FD", 16))
        self.btn_lang.clicked.connect(self.toggle_lang)
        self.btn_about = QPushButton()
        self.btn_about.setIcon(svg_icon("info", "#C4B5FD", 16))
        self.btn_about.clicked.connect(lambda: AboutDialog(self, self.tr).exec())
        for b in (self.btn_connect, self.btn_lang, self.btn_about):
            b.setMinimumHeight(38)
            b.setCursor(Qt.PointingHandCursor)
            th.addWidget(b)
        root.addWidget(top)

        # الوسط: المحتوى يميناً، الشريط الجانبي يساراً
        mid = QHBoxLayout()
        mid.setContentsMargins(0, 0, 0, 0)
        mid.setSpacing(0)
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setIconSize(QSize(18, 18))
        self.tabs.tabBar().setExpanding(False)
        self.tabs.tabBar().setDrawBase(False)
        self.user_page = AppListPage(self.tr)
        self.system_page = AppListPage(self.tr)
        self.ads_page = AdsPage(self.tr, self.label_of, self.icon_of)
        self.install_page = InstallPage(self.tr)
        for p in (self.user_page, self.system_page):
            p.row_action.connect(lambda a, pkg: self.run_batch(a, [pkg]))
            p.selection_changed.connect(self.update_selected_label)
            p.count_changed.connect(self.update_tab_texts)
        self.ads_page.action.connect(lambda a, pkg: self.run_batch(a, [pkg]))
        self.ads_page.selection_changed.connect(self.update_selected_label)
        self.ads_page.toggle_monitor.connect(self.toggle_monitor)
        self.install_page.install_requested.connect(self.start_install)
        for p, ic in ((self.user_page, "grid"), (self.system_page, "cpu"),
                      (self.ads_page, "shield_alert"), (self.install_page, "package")):
            self.tabs.addTab(p, svg_icon(ic, "#E9E3FF", 18), "")
        self.tabs.currentChanged.connect(self.on_tab_changed)
        holder = QWidget()
        hl = QVBoxLayout(holder)
        hl.setContentsMargins(14, 0, 14, 12)
        hl.addWidget(self.tabs)
        mid.addWidget(holder, 1)

        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(212)
        sv = QVBoxLayout(side)
        sv.setContentsMargins(14, 18, 14, 16)
        sv.setSpacing(9)
        self.side_title = QLabel()
        self.side_title.setObjectName("sideTitle")
        self.sel_label = QLabel()
        self.sel_label.setObjectName("chipBlue")
        self.sel_label.setAlignment(Qt.AlignCenter)
        sv.addWidget(self.side_title)
        sv.addWidget(self.sel_label)
        sv.addSpacing(4)
        self.side_btns: Dict[str, QPushButton] = {}

        def add_btn(key: str, icon: str, color: str, handler, obj: str = "side") -> None:
            b = QPushButton()
            b.setObjectName(obj)
            b.setIcon(svg_icon(icon, color, 18))
            b.setIconSize(QSize(18, 18))
            b.setMinimumHeight(44)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(handler)
            sv.addWidget(b)
            self.side_btns[key] = b

        def sep() -> None:
            f = QFrame()
            f.setFixedHeight(1)
            f.setStyleSheet("background:#26273A;")
            sv.addSpacing(2)
            sv.addWidget(f)
            sv.addSpacing(2)

        add_btn("side_freeze", "snow", "#93C5FD",
                lambda: self.run_batch("freeze", self.selected_packages()))
        add_btn("side_unfreeze", "play", "#86EFAC",
                lambda: self.run_batch("unfreeze", self.selected_packages()))
        sep()
        add_btn("side_blocklist", "shield", "#C4B5FD", self.open_blocklist)
        sep()
        add_btn("side_block_net", "wifi_off", "#FCA5A5",
                lambda: self.run_batch("block_net", self.selected_packages()), "sideDanger")
        add_btn("side_allow_net", "wifi", "#86EFAC",
                lambda: self.run_batch("allow_net", self.selected_packages()))
        sv.addStretch(1)
        mid.addWidget(side)
        root.addLayout(mid, 1)

        # الشريط السفلي: الحالة يميناً، المطوّر يساراً
        bottom = QFrame()
        bottom.setObjectName("bottombar")
        bh = QHBoxLayout(bottom)
        bh.setContentsMargins(16, 8, 16, 8)
        self.status_label = QLabel()
        self.status_label.setObjectName("statusChip")
        self.msg_label = QLabel()
        self.msg_label.setObjectName("muted")
        self.dev_label = QLabel()
        self.dev_label.setStyleSheet("color:#C4B5FD;font-weight:600;")
        bh.addWidget(self.status_label)
        bh.addStretch(1)
        bh.addWidget(self.msg_label)
        bh.addStretch(1)
        bh.addWidget(self.dev_label)
        root.addWidget(bottom)

    def retranslate(self) -> None:
        self.btn_connect.setText(self.tr("connect"))
        self.btn_lang.setText(self.tr("lang"))
        self.btn_about.setText(self.tr("about"))
        self.side_title.setText(self.tr("side_title"))
        for k, b in self.side_btns.items():
            b.setText(self.tr(k))
        self.dev_label.setText(self.tr("dev_name"))
        for p in (self.user_page, self.system_page, self.ads_page, self.install_page):
            p.retranslate()
        if self.block_dlg:
            self.block_dlg.retranslate()
        self.update_tab_texts()
        self.update_selected_label()
        self.update_status()

    def update_tab_texts(self) -> None:
        keys = ("tab_installed", "tab_system", "tab_ads", "tab_install")
        pages = (self.user_page, self.system_page, None, None)
        for i, (k, pg) in enumerate(zip(keys, pages)):
            text = self.tr(k)
            if pg is not None and pg.items:
                text += f"  ·  {len(pg.items)}"
            self.tabs.setTabText(i, text)

    def update_selected_label(self) -> None:
        self.sel_label.setText(self.tr("selected", n=len(self.selected_packages())))

    def toggle_lang(self) -> None:
        self.lang = "en" if self.lang == "ar" else "ar"
        self.settings.setValue("lang", self.lang)
        self.retranslate()

    def update_status(self) -> None:
        if self.conn_state == "connected" and self.device:
            color = "#22C55E"
            text = self.tr("st_connected", conn=self.device["conn"], model=self.device["model"])
        else:
            color = "#EF4444"
            text = self.tr({"unauth": "st_unauth", "offline": "st_offline"}.get(self.conn_state, "st_none"))
        self.status_label.setText(f'<span style="color:{color};font-size:15px">●</span>&nbsp; {html.escape(text)}')

    def _show_idle_messages(self) -> None:
        self.user_page.show_message("no_device")
        self.system_page.show_message("no_device")

    # --- الأجهزة -------------------------------------------------------
    def on_connect_clicked(self) -> None:
        self._force_reload = True
        self.watcher.refresh()

    def on_devices(self, devs: list) -> None:
        ready = [d for d in devs if d["state"] == "device"]
        if ready:
            cur = next((d for d in ready if d["serial"] == self.serial), ready[0])
            changed = cur["serial"] != self.serial
            self.device, self.serial, self.conn_state = cur, cur["serial"], "connected"
            self.update_status()
            if changed:
                self.netblocked = adb.load_netblock(self.serial)
            if changed or self._force_reload:
                self._force_reload = False
                self.reload_packages()
            return
        self.stop_monitor()
        self.serial = self.device = None
        self.netblocked = set()
        states = {d["state"] for d in devs}
        self.conn_state = "unauth" if "unauthorized" in states else "offline" if "offline" in states else "none"
        self.update_status()
        self.user_page.clear()
        self.system_page.clear()
        self._show_idle_messages()
        self.loaded = {"user": False, "system": False}
        self._force_reload = False
        self.update_tab_texts()

    # --- الحزم ---------------------------------------------------------
    def reload_packages(self) -> None:
        self.loaded = {"user": False, "system": False}
        self.system_page.clear()
        self.system_page.show_message("loading")
        self.load_kind("user")
        if self.tabs.currentIndex() == 1:
            self.load_kind("system")

    def on_tab_changed(self, i: int) -> None:
        if i == 1 and self.serial and not self.loaded["system"]:
            self.load_kind("system")
        self.update_selected_label()

    def load_kind(self, kind: str) -> None:
        if not self.serial:
            return
        old = self.loaders.get(kind)
        if old and old.isRunning():
            old.requestInterruption()
            self.keep(old)
        page = self._page(kind)
        page.clear()
        page.show_message("loading")
        loader = adb.PackageLoader(self.serial, kind, self.cache)
        self.loaders[kind] = loader
        loader.packages_ready.connect(functools.partial(self._on_pkgs, kind, loader))
        loader.meta_ready.connect(functools.partial(self._on_meta, kind, loader))
        loader.progress.connect(functools.partial(self._on_progress, kind, loader))
        loader.failed.connect(functools.partial(self._on_load_failed, kind, loader))
        self.keep(loader)
        self.loaded[kind] = True
        loader.start()

    def _page(self, kind: str) -> AppListPage:
        return self.user_page if kind == "user" else self.system_page

    def _on_pkgs(self, kind: str, loader, apps: list) -> None:
        if loader is not self.loaders.get(kind):
            return
        for a in apps:
            if a.get("label"):
                self.labels[a["package"]] = a["label"]
            if a.get("icon"):
                self.icons[a["package"]] = a["icon"]
        self._page(kind).set_packages(apps, self.netblocked)

    def _on_meta(self, kind: str, loader, pkg: str, label: str, icon: str) -> None:
        if loader is not self.loaders.get(kind):
            return
        if label:
            self.labels[pkg] = label
        if icon:
            self.icons[pkg] = icon
        self._page(kind).update_meta(pkg, label, icon)

    def _on_progress(self, kind: str, loader, done: int, total: int) -> None:
        if loader is self.loaders.get(kind):
            self._page(kind).set_progress(done, total)

    def _on_load_failed(self, kind: str, loader, err: str) -> None:
        if loader is self.loaders.get(kind):
            self._page(kind).show_message("no_apps")
            self.say(self.tr("load_failed", e=err[:120]))

    # --- العمليات الجماعية ---------------------------------------------
    def selected_packages(self) -> List[str]:
        i = self.tabs.currentIndex()
        if i == 0:
            return self.user_page.selected_packages()
        if i == 1:
            return self.system_page.selected_packages()
        if i == 2:
            return self.ads_page.selected_packages()
        return []

    def run_batch(self, action: str, pkgs: List[str]) -> None:
        if not self.serial:
            self.say(self.tr("no_device"))
            return
        if not pkgs:
            self.say(self.tr("select_first"))
            return
        if self._batch and self._batch.isRunning():
            self.say(self.tr("busy"))
            return
        if action in ("delete", "freeze"):
            names = "\n".join(f"• {self.label_of(p)}  ({p})" for p in pkgs[:12])
            if len(pkgs) > 12:
                names += f"\n… +{len(pkgs) - 12}"
            text = self.tr("confirm_delete" if action == "delete" else "confirm_freeze",
                           n=len(pkgs), names=names)
            if set(pkgs) & self.system_page.packages():
                text += self.tr("confirm_sys")
            if QMessageBox.question(self, self.tr("confirm_title"), text) != QMessageBox.Yes:
                return
        s = self.serial
        fns = {
            "freeze": lambda p: adb.freeze(s, p),
            "unfreeze": lambda p: adb.unfreeze(s, p),
            "delete": lambda p: adb.uninstall(s, p),
            "force_stop": lambda p: adb.force_stop(s, p),
            "block_net": lambda p: adb.block_internet(s, p),
            "allow_net": lambda p: adb.allow_internet(s, p),
        }
        self._stats = {"ok": 0, "fail": 0, "first": ""}
        w = adb.BatchWorker(fns[action], pkgs)
        w.item.connect(functools.partial(self._on_item, action))
        w.finished_all.connect(functools.partial(self._on_batch_done, action))
        self._batch = w
        self.keep(w)
        self.say("…")
        w.start()

    def _on_item(self, action: str, pkg: str, ok: bool, msg: str) -> None:
        if not ok:
            self._stats["fail"] += 1
            if not self._stats["first"]:
                self._stats["first"] = f"{pkg}: {msg.strip().splitlines()[0] if msg.strip() else ''}"
            return
        self._stats["ok"] += 1
        pages = (self.user_page, self.system_page)
        if action in ("freeze", "unfreeze"):
            for p in pages:
                p.set_disabled(pkg, action == "freeze")
        elif action == "delete":
            for p in pages:
                p.remove(pkg)
            self.ads_page.remove(pkg)
        elif action in ("block_net", "allow_net"):
            if action == "block_net":
                self.netblocked.add(pkg)
            else:
                self.netblocked.discard(pkg)
            for p in pages:
                p.set_net(pkg, action == "block_net")
            if self.serial:
                adb.save_netblock(self.serial, self.netblocked)

    def _on_batch_done(self, action: str, *_) -> None:
        st = self._stats
        text = self.tr("done", ok=st["ok"], fail=st["fail"])
        if st["first"]:
            text += "  |  " + st["first"][:110]
        self.say(text)
        self.update_selected_label()
        if self.block_dlg and self.block_dlg.isVisible():
            self.block_dlg.reload()

    def open_blocklist(self) -> None:
        if not self.serial:
            self.say(self.tr("no_device"))
            return
        if self.block_dlg is None or not self.block_dlg.isVisible():
            self.block_dlg = BlocklistDialog(self)
            self.block_dlg.show()
        else:
            self.block_dlg.reload()
            self.block_dlg.raise_()

    # --- مراقبة الإعلانات ----------------------------------------------
    def toggle_monitor(self) -> None:
        if self.monitor and self.monitor.isRunning():
            self.stop_monitor()
            return
        if not self.serial:
            self.say(self.tr("no_device"))
            return
        self.monitor = adb.AdsMonitor(self.serial, 6)
        self.monitor.scan_done.connect(self.ads_page.show_results)
        self.monitor.failed.connect(lambda e: self.say(e[:120]))
        self.keep(self.monitor)
        self.monitor.start()
        self.ads_page.set_running(True)

    def stop_monitor(self) -> None:
        if self.monitor and self.monitor.isRunning():
            self.monitor.requestInterruption()
        self.monitor = None
        self.ads_page.set_running(False)

    # --- التثبيت -------------------------------------------------------
    def start_install(self, files: list) -> None:
        if not self.serial:
            self.say(self.tr("no_device"))
            return
        if not files:
            self.say(self.tr("select_first"))
            return
        if self.install_worker and self.install_worker.isRunning():
            self.say(self.tr("busy"))
            return
        pending = [f for f in files if self.install_page.status.get(f) != "ok"]
        w = adb.InstallWorker(self.serial, pending)
        w.log.connect(self.install_page.log)
        w.item_started.connect(lambda f: (self.install_page.set_status(f, "run"),
                                          self.install_page.log(f"=== {Path(f).name}")))
        w.item_done.connect(self._on_install_done)
        w.finished_all.connect(self._on_install_finished)
        self.install_worker = w
        self.install_page.set_busy(True)
        self.keep(w)
        w.start()

    def _on_install_done(self, f: str, ok: bool, msg: str) -> None:
        self.install_page.set_status(f, "ok" if ok else "fail")
        self.install_page.log(msg.strip() or ("Success" if ok else "Failed"))

    def _on_install_finished(self) -> None:
        self.install_page.set_busy(False)
        if any(v == "ok" for v in self.install_page.status.values()):
            self.load_kind("user")

    # --- السحب والإفلات على النافذة كلها -------------------------------
    def dragEnterEvent(self, e) -> None:  # noqa: N802
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e) -> None:  # noqa: N802
        files = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if files:
            self.tabs.setCurrentWidget(self.install_page)
            self.install_page.add_files(files)
            e.acceptProposedAction()

    def closeEvent(self, e) -> None:  # noqa: N802
        everything = list(self._workers) + [self.watcher]
        for w in everything:
            try:
                w.requestInterruption()
            except RuntimeError:
                pass
        for w in everything:
            try:
                w.wait(2500)
            except RuntimeError:
                pass
        super().closeEvent(e)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setLayoutDirection(Qt.RightToLeft)
    app.setStyleSheet(QSS)
    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
