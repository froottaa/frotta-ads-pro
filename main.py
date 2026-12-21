# -*- coding: utf-8 -*-
"""frotta ads pro - واجهة PySide6 لإدارة تطبيقات أندرويد عبر ADB."""
from __future__ import annotations

import functools
import html
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional, Set

from PySide6.QtCore import QSettings, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QDialog, QFileDialog, QFrame, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow,
    QMessageBox, QPlainTextEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QTabWidget, QVBoxLayout, QWidget,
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
        "side_freeze": "تجميد المحدد", "side_unfreeze": "فك التجميد",
        "side_blocklist": "قائمة الحظر", "side_block_net": "منع الإنترنت",
        "side_allow_net": "السماح بالإنترنت",
        "search": "ابحث بالاسم أو package name...",
        "count": "{shown} / {total} تطبيق",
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
        "ads_start": "بدء المراقبة", "ads_stop": "إيقاف المراقبة",
        "ads_idle": "المراقبة متوقفة", "ads_running": "جارٍ الفحص كل 6 ثوانٍ...",
        "ads_fg": "التطبيق الأمامي: {pkg}",
        "ads_none": "لا توجد تطبيقات مشبوهة حالياً",
        "ads_cols": "التطبيق|التصنيف|السبب|إجراءات",
        "lvl_suspicious": "مشبوه", "lvl_watch": "مراقبة",
        "force_stop": "إيقاف إجباري",
        "r_overlay_bg": "نافذة تراكب فوق التطبيقات وهو في الخلفية",
        "r_overlay_fg": "يستخدم نافذة تراكب",
        "r_ad_activity": "شاشة إعلان: {x}", "r_ad_service": "خدمة إعلانية: {x}",
        "r_fg_service": "خدمة أمامية بالخلفية: {x}", "r_many_services": "{x} خدمات تعمل بالخلفية",
        "drop_here": "اسحب وأفلت ملفات APK / XAPK / APKS / APKM هنا",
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
        "side_freeze": "Freeze Selected", "side_unfreeze": "Unfreeze",
        "side_blocklist": "Blocklist", "side_block_net": "Block Internet",
        "side_allow_net": "Allow Internet",
        "search": "Search by name or package name...",
        "count": "{shown} / {total} apps",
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
        "ads_start": "Start monitoring", "ads_stop": "Stop monitoring",
        "ads_idle": "Monitoring stopped", "ads_running": "Scanning every 6 seconds...",
        "ads_fg": "Foreground app: {pkg}",
        "ads_none": "No suspicious apps right now",
        "ads_cols": "App|Level|Reason|Actions",
        "lvl_suspicious": "Suspicious", "lvl_watch": "Watch",
        "force_stop": "Force stop",
        "r_overlay_bg": "Overlay window drawn from the background",
        "r_overlay_fg": "Uses an overlay window",
        "r_ad_activity": "Ad screen: {x}", "r_ad_service": "Ad service: {x}",
        "r_fg_service": "Foreground service in background: {x}", "r_many_services": "{x} background services",
        "drop_here": "Drag & drop APK / XAPK / APKS / APKM files here",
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

QSS = """
* { font-family: 'Segoe UI', 'Tahoma', sans-serif; font-size: 13px; color: #E6E6F0; }
QMainWindow, QDialog, QMessageBox { background: #12131C; }
QFrame#topbar, QFrame#sidebar, QFrame#bottombar { background: #181925; border: none; }
QFrame#topbar { border-bottom: 1px solid #2A2B3D; }
QFrame#bottombar { border-top: 1px solid #2A2B3D; }
QFrame#sidebar { border-right: 1px solid #2A2B3D; }
QLabel#logo { font-size: 20px; font-weight: 700; color: #FFFFFF; }
QLabel#muted, QLabel#appPkg { color: #8A8CA5; font-size: 11px; }
QLabel#appName { font-size: 14px; font-weight: 600; }
QLabel#tag { color: #F59E0B; font-size: 11px; font-weight: 600; }
QPushButton { background: #232437; border: 1px solid #2F3048; border-radius: 8px; padding: 8px 14px; }
QPushButton:hover { background: #2D2E47; border-color: #8B5CF6; }
QPushButton:disabled { color: #5A5C74; background: #1B1C2A; }
QPushButton#primary { background: #8B5CF6; border-color: #8B5CF6; color: white; font-weight: 600; }
QPushButton#primary:hover { background: #A78BFA; }
QPushButton#danger { background: #3A1E2A; border-color: #7F2A3D; color: #FCA5A5; }
QPushButton#danger:hover { background: #5A2433; border-color: #EF4444; }
QPushButton#side { text-align: center; padding: 11px 10px; }
QPushButton#mini { padding: 5px 10px; font-size: 12px; }
QLineEdit { background: #1A1B27; border: 1px solid #2F3048; border-radius: 8px; padding: 8px 12px; }
QLineEdit:focus { border-color: #8B5CF6; }
QTabWidget::pane { border: none; }
QTabBar::tab { background: transparent; padding: 11px 18px; color: #8A8CA5; border-bottom: 2px solid transparent; font-weight: 600; }
QTabBar::tab:selected { color: #FFFFFF; border-bottom: 2px solid #8B5CF6; }
QTabBar::tab:hover { color: #C4B5FD; }
QListWidget, QTableWidget, QPlainTextEdit { background: #161722; border: 1px solid #2A2B3D; border-radius: 10px; outline: none; }
QListWidget::item { border-bottom: 1px solid #20212F; }
QListWidget::item:selected { background: rgba(139,92,246,0.22); }
QListWidget::item:hover { background: rgba(139,92,246,0.10); }
QHeaderView::section { background: #1A1B27; color: #8A8CA5; border: none; padding: 8px; font-weight: 600; }
QTableWidget { gridline-color: #20212F; }
QTableWidget::item:selected { background: rgba(139,92,246,0.22); }
QFrame#drop { border: 2px dashed #4B3B8F; border-radius: 14px; background: #161722; }
QFrame#drop[hover="true"] { border-color: #8B5CF6; background: #1D1B30; }
QScrollBar:vertical { background: transparent; width: 10px; }
QScrollBar::handle:vertical { background: #34364F; border-radius: 5px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QToolTip { background: #232437; color: white; border: 1px solid #8B5CF6; }
"""


def pretty_name(pkg: str) -> str:
    return pkg.split(".")[-1].replace("_", " ").replace("-", " ").title() or pkg


def placeholder(pkg: str, size: int = 44) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor.fromHsv(sum(ord(c) for c in pkg) % 360, 140, 170))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(0, 0, size, size, 10, 10)
    p.setPen(QColor("white"))
    f = QFont()
    f.setBold(True)
    f.setPixelSize(int(size * 0.45))
    p.setFont(f)
    p.drawText(pm.rect(), Qt.AlignCenter, (pretty_name(pkg)[:1] or "?").upper())
    p.end()
    return pm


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
        lay.setContentsMargins(12, 8, 12, 8)
        lay.setSpacing(12)
        self.icon = QLabel()
        self.icon.setFixedSize(44, 44)
        lay.addWidget(self.icon)

        col = QVBoxLayout()
        col.setSpacing(2)
        self.name = QLabel()
        self.name.setObjectName("appName")
        self.pk = QLabel(self.pkg)
        self.pk.setObjectName("appPkg")
        self.pk.setLayoutDirection(Qt.LeftToRight)
        self.pk.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        col.addWidget(self.name)
        col.addWidget(self.pk)
        lay.addLayout(col, 1)

        self.tags = QLabel()
        self.tags.setObjectName("tag")
        lay.addWidget(self.tags)
        self.btn_freeze = QPushButton()
        self.btn_freeze.setObjectName("mini")
        self.btn_del = QPushButton()
        self.btn_del.setObjectName("danger")
        self.btn_del.setProperty("class", "mini")
        self.btn_del.setStyleSheet("padding:5px 10px;font-size:12px;")
        lay.addWidget(self.btn_freeze)
        lay.addWidget(self.btn_del)
        self.btn_freeze.clicked.connect(lambda: self.freeze_clicked.emit(self))
        self.btn_del.clicked.connect(lambda: self.delete_clicked.emit(self))

        self.set_icon(app.get("icon", ""))
        self.refresh()

    def set_icon(self, path: str) -> None:
        pm = QPixmap(path) if path else QPixmap()
        if pm.isNull():
            pm = placeholder(self.pkg)
        else:
            pm = pm.scaled(44, 44, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.icon.setPixmap(pm)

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
        self.btn_freeze.setText(self.tr_("unfreeze" if self.disabled else "freeze"))
        self.btn_del.setText(self.tr_("delete"))
        tags = []
        if self.disabled:
            tags.append(self.tr_("tag_frozen"))
        if self.net_blocked:
            tags.append(self.tr_("tag_net"))
        self.tags.setText(" • ".join(tags))


# ----------------------------------------------------------------------------
# صفحة قائمة التطبيقات
# ----------------------------------------------------------------------------
class AppListPage(QWidget):
    row_action = Signal(str, str)  # action, pkg

    def __init__(self, tr: Callable[..., str]) -> None:
        super().__init__()
        self.tr_ = tr
        self.rows: Dict[str, AppRow] = {}
        self.items: Dict[str, QListWidgetItem] = {}

        v = QVBoxLayout(self)
        v.setContentsMargins(12, 12, 12, 12)
        v.setSpacing(10)
        top = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.apply_filter)
        self.counter = QLabel()
        self.counter.setObjectName("muted")
        top.addWidget(self.search, 1)
        top.addWidget(self.counter)
        v.addLayout(top)
        self.list = QListWidget()
        self.list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        v.addWidget(self.list, 1)
        self.retranslate()

    def retranslate(self) -> None:
        self.search.setPlaceholderText(self.tr_("search"))
        for r in self.rows.values():
            r.refresh()
        self.update_counter()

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
            item.setSizeHint(QSize(0, 66))
            self.list.setItemWidget(item, row)
            self.rows[app["package"]] = row
            self.items[app["package"]] = item
        self.list.setUpdatesEnabled(True)
        self.apply_filter()

    def clear(self) -> None:
        self.list.clear()
        self.rows.clear()
        self.items.clear()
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


# ----------------------------------------------------------------------------
# صفحة إزالة الإعلانات
# ----------------------------------------------------------------------------
class AdsPage(QWidget):
    toggle_monitor = Signal()
    action = Signal(str, str)

    def __init__(self, tr: Callable[..., str], label_of: Callable[[str], str]) -> None:
        super().__init__()
        self.tr_, self.label_of = tr, label_of
        self.running = False
        self.last = ([], "")

        v = QVBoxLayout(self)
        v.setContentsMargins(12, 12, 12, 12)
        v.setSpacing(10)
        top = QHBoxLayout()
        self.btn = QPushButton()
        self.btn.setObjectName("primary")
        self.btn.clicked.connect(self.toggle_monitor.emit)
        self.status = QLabel()
        self.status.setObjectName("muted")
        self.fg = QLabel()
        self.fg.setObjectName("muted")
        self.fg.setLayoutDirection(Qt.LeftToRight)
        top.addWidget(self.btn)
        top.addWidget(self.status, 1)
        top.addWidget(self.fg)
        v.addLayout(top)

        self.table = QTableWidget(0, 4)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.Stretch)
        hh.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        v.addWidget(self.table, 1)
        self.empty = QLabel()
        self.empty.setObjectName("muted")
        self.empty.setAlignment(Qt.AlignCenter)
        v.addWidget(self.empty)
        self.retranslate()

    def retranslate(self) -> None:
        self.btn.setText(self.tr_("ads_stop" if self.running else "ads_start"))
        self.status.setText(self.tr_("ads_running" if self.running else "ads_idle"))
        self.table.setHorizontalHeaderLabels(self.tr_("ads_cols").split("|"))
        self.show_results(*self.last)

    def set_running(self, v: bool) -> None:
        self.running = v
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
        self.fg.setText(self.tr_("ads_fg", pkg=fg) if fg else "")
        self.table.setRowCount(0)
        self.empty.setText(self.tr_("ads_none") if self.running and not results else "")
        for res in results:
            pkg = res["package"]
            r = self.table.rowCount()
            self.table.insertRow(r)
            self.table.setRowHeight(r, 52)
            name = QTableWidgetItem(f"{self.label_of(pkg)}\n{pkg}")
            name.setData(Qt.UserRole, pkg)
            lvl = QTableWidgetItem(self.tr_("lvl_" + res["level"]))
            lvl.setForeground(QBrush(QColor("#EF4444" if res["level"] == "suspicious" else "#F59E0B")))
            why = QTableWidgetItem("\n".join(self.tr_("r_" + c, x=a) for c, a in res["reasons"]))
            for it in (name, lvl, why):
                it.setFlags(it.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(r, 0, name)
            self.table.setItem(r, 1, lvl)
            self.table.setItem(r, 2, why)
            self.table.setCellWidget(r, 3, self._actions(pkg))
            self.table.setRowHeight(r, max(52, 20 * max(1, len(res["reasons"])) + 14))
            if pkg in keep:
                self.table.selectRow(r)

    def _actions(self, pkg: str) -> QWidget:
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(6, 4, 6, 4)
        h.setSpacing(6)
        for act, key, obj in (("force_stop", "force_stop", "mini"), ("freeze", "freeze", "mini"),
                              ("delete", "delete", "danger")):
            b = QPushButton(self.tr_(key))
            b.setObjectName(obj)
            b.setStyleSheet("padding:5px 10px;font-size:12px;")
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
        self.setMinimumHeight(120)
        v = QVBoxLayout(self)
        self.label = QLabel()
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setStyleSheet("font-size:15px;color:#C4B5FD;")
        v.addWidget(self.label)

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
        v.setContentsMargins(12, 12, 12, 12)
        v.setSpacing(10)
        self.drop = DropZone()
        self.drop.files_dropped.connect(self.add_files)
        v.addWidget(self.drop)
        row = QHBoxLayout()
        self.btn_pick = QPushButton()
        self.btn_pick.clicked.connect(self.pick)
        self.btn_install = QPushButton()
        self.btn_install.setObjectName("primary")
        self.btn_install.clicked.connect(lambda: self.install_requested.emit(list(self.files)))
        self.btn_clear = QPushButton()
        self.btn_clear.clicked.connect(self.clear)
        row.addWidget(self.btn_pick)
        row.addWidget(self.btn_install)
        row.addWidget(self.btn_clear)
        row.addStretch(1)
        v.addLayout(row)
        self.list = QListWidget()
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
        self.drop.label.setText("⬇  " + self.tr_("drop_here"))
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
        colors = {"wait": "#8A8CA5", "run": "#8B5CF6", "ok": "#22C55E", "fail": "#EF4444"}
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
        self.setMinimumWidth(420)
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 24, 24, 20)
        v.setSpacing(10)
        logo = QLabel('frotta <span style="color:#8B5CF6">ads pro</span>')
        logo.setObjectName("logo")
        logo.setAlignment(Qt.AlignCenter)
        logo.setStyleSheet("font-size:26px;font-weight:700;")
        v.addWidget(logo)
        d = QLabel(tr("about_desc"))
        d.setWordWrap(True)
        d.setAlignment(Qt.AlignCenter)
        v.addWidget(d)
        cap = QLabel(tr("about_dev"))
        cap.setObjectName("muted")
        cap.setAlignment(Qt.AlignCenter)
        v.addWidget(cap)
        name = QLabel(tr("dev_name"))
        name.setAlignment(Qt.AlignCenter)
        name.setStyleSheet("font-size:17px;font-weight:700;color:#C4B5FD;")
        v.addWidget(name)
        b = QPushButton(tr("close"))
        b.setObjectName("primary")
        b.clicked.connect(self.accept)
        v.addWidget(b)


class BlocklistDialog(QDialog):
    def __init__(self, win: "MainWindow") -> None:
        super().__init__(win)
        self.win = win
        self.setLayoutDirection(Qt.RightToLeft)
        self.resize(580, 520)
        v = QVBoxLayout(self)
        self.list = QListWidget()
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
        self.resize(1200, 740)
        self.setAcceptDrops(True)
        self._build_ui()
        self.retranslate()

        self.msg_timer = QTimer(self)
        self.msg_timer.setSingleShot(True)
        self.msg_timer.timeout.connect(lambda: self.msg_label.setText(""))

        self.watcher = adb.DeviceWatcher()
        self.watcher.devices_changed.connect(self.on_devices)
        self.watcher.start()

    # --- أدوات ---------------------------------------------------------
    def tr(self, key: str, **kw) -> str:  # type: ignore[override]
        s = TR[self.lang].get(key, key)
        return s.format(**kw) if kw else s

    def label_of(self, pkg: str) -> str:
        return self.labels.get(pkg) or pretty_name(pkg)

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
        th.setContentsMargins(16, 10, 16, 10)
        th.setSpacing(8)
        self.logo = QLabel('◆ frotta <span style="color:#8B5CF6">ads pro</span>')
        self.logo.setObjectName("logo")
        self.logo.setLayoutDirection(Qt.LeftToRight)
        th.addWidget(self.logo)
        th.addStretch(1)
        self.btn_connect = QPushButton()
        self.btn_connect.setObjectName("primary")
        self.btn_connect.clicked.connect(self.on_connect_clicked)
        self.btn_lang = QPushButton()
        self.btn_lang.clicked.connect(self.toggle_lang)
        self.btn_about = QPushButton()
        self.btn_about.clicked.connect(lambda: AboutDialog(self, self.tr).exec())
        for b in (self.btn_connect, self.btn_lang, self.btn_about):
            th.addWidget(b)
        root.addWidget(top)

        # الوسط: المحتوى يميناً، الشريط الجانبي يساراً
        mid = QHBoxLayout()
        mid.setContentsMargins(0, 0, 0, 0)
        mid.setSpacing(0)
        self.tabs = QTabWidget()
        self.user_page = AppListPage(self.tr)
        self.system_page = AppListPage(self.tr)
        self.ads_page = AdsPage(self.tr, self.label_of)
        self.install_page = InstallPage(self.tr)
        for p in (self.user_page, self.system_page):
            p.row_action.connect(lambda a, pkg: self.run_batch(a, [pkg]))
        self.ads_page.action.connect(lambda a, pkg: self.run_batch(a, [pkg]))
        self.ads_page.toggle_monitor.connect(self.toggle_monitor)
        self.install_page.install_requested.connect(self.start_install)
        for p in (self.user_page, self.system_page, self.ads_page, self.install_page):
            self.tabs.addTab(p, "")
        self.tabs.currentChanged.connect(self.on_tab_changed)
        mid.addWidget(self.tabs, 1)

        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(200)
        sv = QVBoxLayout(side)
        sv.setContentsMargins(12, 16, 12, 16)
        sv.setSpacing(10)
        self.side_btns: Dict[str, QPushButton] = {}
        for key, handler, obj in (
            ("side_freeze", lambda: self.run_batch("freeze", self.selected_packages()), ""),
            ("side_unfreeze", lambda: self.run_batch("unfreeze", self.selected_packages()), ""),
            ("side_blocklist", self.open_blocklist, ""),
            ("side_block_net", lambda: self.run_batch("block_net", self.selected_packages()), "danger"),
            ("side_allow_net", lambda: self.run_batch("allow_net", self.selected_packages()), ""),
        ):
            b = QPushButton()
            b.setProperty("side", True)
            if obj:
                b.setObjectName(obj)
            b.setMinimumHeight(42)
            b.clicked.connect(handler)
            sv.addWidget(b)
            self.side_btns[key] = b
        sv.addStretch(1)
        mid.addWidget(side)
        root.addLayout(mid, 1)

        # الشريط السفلي: الحالة يميناً، المطوّر يساراً
        bottom = QFrame()
        bottom.setObjectName("bottombar")
        bh = QHBoxLayout(bottom)
        bh.setContentsMargins(16, 7, 16, 7)
        self.status_label = QLabel()
        self.msg_label = QLabel()
        self.msg_label.setObjectName("muted")
        self.dev_label = QLabel()
        self.dev_label.setObjectName("muted")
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
        for i, k in enumerate(("tab_installed", "tab_system", "tab_ads", "tab_install")):
            self.tabs.setTabText(i, self.tr(k))
        for k, b in self.side_btns.items():
            b.setText(self.tr(k))
        self.dev_label.setText(self.tr("dev_name"))
        for p in (self.user_page, self.system_page, self.ads_page, self.install_page):
            p.retranslate()
        if self.block_dlg:
            self.block_dlg.retranslate()
        self.update_status()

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
        self.status_label.setText(f'<span style="color:{color}">●</span> {html.escape(text)}')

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
        self.loaded = {"user": False, "system": False}
        self._force_reload = False

    # --- الحزم ---------------------------------------------------------
    def reload_packages(self) -> None:
        self.loaded = {"user": False, "system": False}
        self.load_kind("user")
        if self.tabs.currentIndex() == 1:
            self.load_kind("system")

    def on_tab_changed(self, i: int) -> None:
        if i == 1 and self.serial and not self.loaded["system"]:
            self.load_kind("system")

    def load_kind(self, kind: str) -> None:
        if not self.serial:
            return
        old = self.loaders.get(kind)
        if old and old.isRunning():
            old.requestInterruption()
            self.keep(old)
        loader = adb.PackageLoader(self.serial, kind, self.cache)
        self.loaders[kind] = loader
        loader.packages_ready.connect(functools.partial(self._on_pkgs, kind, loader))
        loader.meta_ready.connect(functools.partial(self._on_meta, kind, loader))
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
        self._page(kind).set_packages(apps, self.netblocked)

    def _on_meta(self, kind: str, loader, pkg: str, label: str, icon: str) -> None:
        if loader is not self.loaders.get(kind):
            return
        if label:
            self.labels[pkg] = label
        self._page(kind).update_meta(pkg, label, icon)

    def _on_load_failed(self, kind: str, loader, err: str) -> None:
        if loader is self.loaders.get(kind):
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
        self.watcher.requestInterruption()
        for w in list(self._workers) + [self.watcher]:
            try:
                w.requestInterruption()
            except RuntimeError:
                pass
        for w in list(self._workers) + [self.watcher]:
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
