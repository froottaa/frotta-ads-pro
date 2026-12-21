# -*- coding: utf-8 -*-
"""frotta ads pro - طبقة ADB: الأوامر + الكاش + خيوط QThread."""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Set, Tuple

from PySide6.QtCore import QRect, Qt, QThread, Signal
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

logging.getLogger("pyaxmlparser").setLevel(logging.CRITICAL)

CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


# ----------------------------------------------------------------------------
# مسارات
# ----------------------------------------------------------------------------
def base_dir() -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


def data_dir() -> Path:
    root = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    p = Path(root) / "frotta_ads_pro"
    (p / "icons").mkdir(parents=True, exist_ok=True)
    return p


def find_adb() -> str:
    exe = "adb.exe" if os.name == "nt" else "adb"
    candidates = [
        base_dir() / "platform-tools" / exe,
        Path(sys.argv[0]).resolve().parent / "platform-tools" / exe,
        Path.cwd() / "platform-tools" / exe,
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    return shutil.which("adb") or exe


# ----------------------------------------------------------------------------
# تشغيل ADB
# ----------------------------------------------------------------------------
@dataclass
class AdbResult:
    code: int
    out: str
    err: str

    @property
    def text(self) -> str:
        return (self.out + "\n" + self.err).strip()


def run_adb(args: List[str], serial: Optional[str] = None, timeout: int = 60) -> AdbResult:
    cmd = [find_adb()]
    if serial:
        cmd += ["-s", serial]
    cmd += list(args)
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout,
                           creationflags=CREATE_NO_WINDOW)
    except FileNotFoundError:
        return AdbResult(-1, "", "adb not found")
    except subprocess.TimeoutExpired:
        return AdbResult(-2, "", "timeout")
    except Exception as e:  # noqa: BLE001
        return AdbResult(-3, "", str(e))
    out = p.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
    err = p.stderr.decode("utf-8", "replace").replace("\r\n", "\n")
    return AdbResult(p.returncode, out, err)


def shell(serial: str, command: str, timeout: int = 60) -> AdbResult:
    return run_adb(["shell", command], serial, timeout)


_BAD = re.compile(r"(exception|unknown command|error|usage:|not found|failure|denied|invalid)", re.I)


def _ok_text(r: AdbResult) -> bool:
    return r.code == 0 and not _BAD.search(r.text)


def _pkg_ok(pkg: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_.]+", pkg or ""):
        raise ValueError(f"invalid package name: {pkg!r}")
    return pkg


# ----------------------------------------------------------------------------
# الأجهزة
# ----------------------------------------------------------------------------
def list_devices() -> List[Dict[str, str]]:
    r = run_adb(["devices", "-l"], timeout=15)
    devs: List[Dict[str, str]] = []
    for line in r.out.splitlines()[1:]:
        line = line.strip()
        if not line or line.startswith("*"):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        serial, state = parts[0], parts[1]
        info = dict(p.split(":", 1) for p in parts[2:] if ":" in p)
        model = (info.get("model") or info.get("device") or serial).replace("_", " ")
        if "usb" in info:
            conn = "USB"
        elif ":" in serial:
            conn = "Wi-Fi"
        else:
            conn = "USB"
        devs.append({"serial": serial, "state": state, "model": model, "conn": conn})
    return devs


def getprop(serial: str, prop: str) -> str:
    return shell(serial, f"getprop {prop}", 15).out.strip()


# ----------------------------------------------------------------------------
# الحزم
# ----------------------------------------------------------------------------
def list_packages(serial: str, kind: str) -> List[Dict[str, str]]:
    flag = "-3" if kind == "user" else "-s"
    r = shell(serial, f"pm list packages -f {flag}", 60)
    if r.code != 0 and not r.out.strip():
        raise RuntimeError(r.text or "pm list packages failed")
    items = []
    for line in r.out.splitlines():
        line = line.strip()
        if not line.startswith("package:") or "=" not in line:
            continue
        path, pkg = line[8:].rsplit("=", 1)
        items.append({"package": pkg.strip(), "path": path.strip()})
    items.sort(key=lambda x: x["package"])
    return items


def list_disabled(serial: str) -> List[str]:
    r = shell(serial, "pm list packages -d", 30)
    return [l.strip()[8:] for l in r.out.splitlines() if l.strip().startswith("package:")]


def remote_sizes(serial: str, paths: List[str]) -> Dict[str, int]:
    sizes: Dict[str, int] = {}
    for i in range(0, len(paths), 25):
        chunk = paths[i:i + 25]
        q = " ".join("'" + p.replace("'", "'\\''") + "'" for p in chunk)
        r = shell(serial, "stat -c '%s %n' " + q, 30)
        for line in r.out.splitlines():
            parts = line.strip().split(" ", 1)
            if len(parts) == 2 and parts[0].isdigit():
                sizes[parts[1]] = int(parts[0])
    return sizes


# ----------------------------------------------------------------------------
# كاش الأسماء والأيقونات + استخراج الأيقونات (PNG / WebP / Adaptive / Vector)
# ----------------------------------------------------------------------------
CACHE_VERSION = 3
RASTER = (".png", ".webp", ".jpg", ".jpeg")
ANS = "{http://schemas.android.com/apk/res/android}"
_render_lock = threading.Lock()


def log_error(msg: str) -> None:
    try:
        f = data_dir() / "errors.log"
        if f.exists() and f.stat().st_size > 200_000:
            f.unlink()
        with open(f, "a", encoding="utf-8") as fh:
            fh.write(msg + "\n")
    except Exception:  # noqa: BLE001
        pass


def parser_status() -> str:
    """نص الخطأ إن تعذّر استيراد pyaxmlparser، وإلا نص فارغ."""
    try:
        from pyaxmlparser import APK  # noqa: F401
        return ""
    except Exception as e:  # noqa: BLE001
        log_error(f"pyaxmlparser import failed: {type(e).__name__}: {e}")
        return f"{type(e).__name__}: {e}"


class AppCache:
    def __init__(self) -> None:
        self.dir = data_dir()
        self.icons = self.dir / "icons"
        self.file = self.dir / "cache.json"
        self.lock = threading.Lock()
        self.meta: Dict[str, Dict] = {}
        try:
            raw = json.loads(self.file.read_text(encoding="utf-8"))
            if raw.get("v") == CACHE_VERSION:
                self.meta = raw.get("apps", {})
        except Exception:  # noqa: BLE001
            self.meta = {}

    def get(self, pkg: str, path: str) -> Optional[Dict]:
        with self.lock:
            e = self.meta.get(pkg)
        if not e or e.get("path") != path:
            return None
        if e.get("icon"):
            return e if (self.icons / e["icon"]).exists() else None
        if e.get("final") or e.get("tries", 0) >= 2:
            return e
        return None  # أعد المحاولة لاحقاً

    def icon_path(self, entry: Optional[Dict]) -> str:
        if entry and entry.get("icon"):
            p = self.icons / entry["icon"]
            if p.exists():
                return str(p)
        return ""

    def put(self, pkg: str, path: str, label: str, icon: str, final: bool = False) -> None:
        with self.lock:
            old = self.meta.get(pkg)
            tries = (old.get("tries", 0) + 1) if old and old.get("path") == path else 1
            self.meta[pkg] = {"path": path, "label": label, "icon": icon,
                              "tries": tries, "final": final}

    def save(self) -> None:
        with self.lock:
            try:
                self.file.write_text(json.dumps({"v": CACHE_VERSION, "apps": self.meta},
                                                ensure_ascii=False), encoding="utf-8")
            except Exception:  # noqa: BLE001
                pass

    def save_icon(self, pkg: str, img: Optional[QImage]) -> str:
        if img is None or img.isNull():
            return ""
        img = img.scaled(96, 96, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        name = hashlib.md5(pkg.encode()).hexdigest() + ".png"
        return name if img.save(str(self.icons / name), "PNG") else ""


def _local(tag) -> str:
    return tag.split("}")[-1] if isinstance(tag, str) else ""


def _num(v, default: float = 0.0) -> float:
    if v is None:
        return default
    m = re.search(r"-?\d+(?:\.\d+)?(?:[eE]-?\d+)?", str(v))
    return float(m.group()) if m else default


def _new_image(size: int) -> QImage:
    img = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    return img


def _axml_root(apk, path: str):
    data = apk.get_file(path)
    try:
        from pyaxmlparser.axmlprinter import AXMLPrinter
    except ImportError:
        from pyaxmlparser.core import AXMLPrinter  # type: ignore
    p = AXMLPrinter(data)
    if hasattr(p, "get_xml_obj"):
        return p.get_xml_obj()
    from lxml import etree
    return etree.fromstring(p.get_buff())


class _IconRenderer:
    """يحوّل أيقونات XML (adaptive / vector / layer-list ...) إلى صورة."""

    def __init__(self, apk) -> None:
        self.apk = apk
        try:
            self.arsc = apk.get_android_resources()
        except Exception:  # noqa: BLE001
            self.arsc = None

    # --- الموارد ---
    def best(self, ref: str) -> str:
        if not self.arsc or not ref.startswith("@") or ref.startswith("@android"):
            return ""
        s = ref[1:].lower().replace("ref/", "").replace("0x", "")
        try:
            rid = int(s, 16)
            cands = self.arsc.get_resolved_res_configs(rid)
        except Exception:  # noqa: BLE001
            return ""
        best, score = "", -2
        for cfg, val in cands:
            try:
                d = cfg.get_density()
            except Exception:  # noqa: BLE001
                d = 0
            sc = d if d <= 640 else -1
            if sc > score:
                best, score = str(val), sc
        return best

    def color(self, v: Optional[str], depth: int = 0):
        if not v or depth > 3:
            return None
        if v.startswith("@"):
            return self.color(self.best(v), depth + 1)
        if not v.startswith("#"):
            return None
        s = v[1:]
        try:
            if len(s) == 8:
                return "#" + s[2:], int(s[:2], 16) / 255
            if len(s) == 6:
                return "#" + s, 1.0
            if len(s) == 4:
                return "#" + "".join(c * 2 for c in s[1:]), int(s[0] * 2, 16) / 255
            if len(s) == 3:
                return "#" + "".join(c * 2 for c in s), 1.0
        except ValueError:
            pass
        return None

    # --- الرسم ---
    def render(self, src, size: int, depth: int = 0) -> Optional[QImage]:
        if not src or depth > 5:
            return None
        src = str(src)
        if src.startswith("@"):
            return self.render(self.best(src), size, depth + 1)
        if src.startswith("#"):
            c = self.color(src)
            if not c:
                return None
            col = QColor(c[0])
            col.setAlphaF(c[1])
            img = _new_image(size)
            img.fill(col)
            return img
        low = src.lower()
        try:
            if low.endswith(RASTER):
                im = QImage.fromData(self.apk.get_file(src))
                if im.isNull():
                    return None
                out = _new_image(size)
                p = QPainter(out)
                p.setRenderHint(QPainter.SmoothPixmapTransform)
                p.drawImage(QRect(0, 0, size, size), im)
                p.end()
                return out
            if low.endswith(".xml"):
                return self.element(_axml_root(self.apk, src), size, depth)
        except Exception as e:  # noqa: BLE001
            log_error(f"render {src}: {type(e).__name__}: {e}")
        return None

    def _first_child(self, node):
        for ch in node:
            if isinstance(ch.tag, str):
                return ch
        return None

    def element(self, root, size: int, depth: int = 0) -> Optional[QImage]:
        t = _local(root.tag)
        if t == "vector":
            return self.vector(root, size)
        if t == "adaptive-icon":
            return self.adaptive(root, size, depth)
        if t in ("inset", "clip", "scale", "rotate"):
            d = root.get(ANS + "drawable")
            if d:
                return self.render(d, size, depth + 1)
            ch = self._first_child(root)
            return self.element(ch, size, depth + 1) if ch is not None else None
        if t == "bitmap":
            return self.render(root.get(ANS + "src"), size, depth + 1)
        if t == "layer-list":
            out = _new_image(size)
            p = QPainter(out)
            for it in root:
                d = it.get(ANS + "drawable")
                if d:
                    im = self.render(d, size, depth + 1)
                else:
                    ch = self._first_child(it)
                    im = self.element(ch, size, depth + 1) if ch is not None else None
                if im is not None:
                    p.drawImage(0, 0, im)
            p.end()
            return out
        if t == "shape":
            for ch in root:
                if _local(ch.tag) == "solid":
                    return self.render(ch.get(ANS + "color"), size, depth + 1)
        return None

    def adaptive(self, root, size: int, depth: int) -> Optional[QImage]:
        L = 216  # 108dp * 2
        layers: Dict[str, Optional[QImage]] = {}
        for ch in root:
            t = _local(ch.tag)
            if t not in ("background", "foreground"):
                continue
            d = ch.get(ANS + "drawable")
            if d:
                layers[t] = self.render(d, L, depth + 1)
            else:
                inner = self._first_child(ch)
                layers[t] = self.element(inner, L, depth + 1) if inner is not None else None
        if not layers.get("background") and not layers.get("foreground"):
            return None
        canvas = _new_image(L)
        p = QPainter(canvas)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        for k in ("background", "foreground"):
            if layers.get(k) is not None:
                p.drawImage(0, 0, layers[k])
        p.end()
        crop = canvas.copy(36, 36, 144, 144)  # المنطقة المرئية 72dp من 108dp
        return crop.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)

    # --- Vector -> SVG ---
    def _paint(self, node, attr: str):
        v = node.get(ANS + attr)
        if v is None:
            for sub in node:
                if _local(sub.tag) == "attr" and str(sub.get("name", "")).endswith(attr):
                    g = self._first_child(sub)
                    if g is None:
                        continue
                    cols = [it.get(ANS + "color") for it in g if _local(it.tag) == "item"]
                    cols += [g.get(ANS + "startColor"), g.get(ANS + "endColor")]
                    v = next((c for c in cols if c), None)
                    break
        return self.color(v) if v else None

    def _walk(self, node, parts: List[str]) -> None:
        for ch in node:
            t = _local(ch.tag)
            if t == "group":
                tx, ty = _num(ch.get(ANS + "translateX")), _num(ch.get(ANS + "translateY"))
                px, py = _num(ch.get(ANS + "pivotX")), _num(ch.get(ANS + "pivotY"))
                rot = _num(ch.get(ANS + "rotation"))
                sx, sy = _num(ch.get(ANS + "scaleX"), 1.0), _num(ch.get(ANS + "scaleY"), 1.0)
                parts.append(f'<g transform="translate({tx} {ty}) translate({px} {py}) '
                             f'rotate({rot}) scale({sx} {sy}) translate({-px} {-py})">')
                self._walk(ch, parts)
                parts.append("</g>")
            elif t == "path":
                d = ch.get(ANS + "pathData")
                if not d:
                    continue
                attrs = [f'd="{d.replace(chr(34), "")}"']
                fill = self._paint(ch, "fillColor")
                if fill:
                    op = fill[1] * _num(ch.get(ANS + "fillAlpha"), 1.0)
                    attrs.append(f'fill="{fill[0]}" fill-opacity="{op:.3f}"')
                else:
                    attrs.append('fill="none"')
                ft = str(ch.get(ANS + "fillType", "")).lower()
                if ft in ("1", "evenodd"):
                    attrs.append('fill-rule="evenodd"')
                stroke = self._paint(ch, "strokeColor")
                if stroke:
                    sop = stroke[1] * _num(ch.get(ANS + "strokeAlpha"), 1.0)
                    attrs.append(f'stroke="{stroke[0]}" stroke-opacity="{sop:.3f}" '
                                 f'stroke-width="{_num(ch.get(ANS + "strokeWidth"), 0)}"')
                    cap = str(ch.get(ANS + "strokeLineCap", "")).lower()
                    cap = {"0": "butt", "1": "round", "2": "square"}.get(cap, cap)
                    join = str(ch.get(ANS + "strokeLineJoin", "")).lower()
                    join = {"0": "miter", "1": "round", "2": "bevel"}.get(join, join)
                    if cap in ("butt", "round", "square"):
                        attrs.append(f'stroke-linecap="{cap}"')
                    if join in ("miter", "round", "bevel"):
                        attrs.append(f'stroke-linejoin="{join}"')
                parts.append("<path " + " ".join(attrs) + "/>")

    def vector(self, root, size: int) -> Optional[QImage]:
        vw = _num(root.get(ANS + "viewportWidth"), 24) or 24
        vh = _num(root.get(ANS + "viewportHeight"), 24) or 24
        parts: List[str] = []
        self._walk(root, parts)
        if not parts:
            return None
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vw} {vh}" '
               f'width="{size}" height="{size}">' + "".join(parts) + "</svg>")
        r = QSvgRenderer(svg.encode("utf-8"))
        if not r.isValid():
            return None
        img = _new_image(size)
        p = QPainter(img)
        r.render(p)
        p.end()
        return img


def _best_zip_icon(apk_path: str) -> Optional[QImage]:
    """بديل أخير: أفضل صورة PNG/WebP داخل الـ APK بحسب الاسم والحجم."""
    try:
        rx = re.compile(r"^res/(?:mipmap|drawable)[^/]*/([^/]+)\.(?:png|webp)$", re.I)
        best, best_key = None, (-1, -1)
        with zipfile.ZipFile(apk_path) as zf:
            for info in zf.infolist():
                m = rx.match(info.filename)
                if not m:
                    continue
                name = m.group(1).lower()
                if "background" in name or "monochrome" in name:
                    pr = 0
                elif name in ("ic_launcher", "app_icon", "icon", "ic_app", "launcher_icon"):
                    pr = 4
                elif name.startswith("ic_launcher") and "foreground" not in name:
                    pr = 3
                elif "launcher" in name or "logo" in name or "icon" in name:
                    pr = 2
                else:
                    continue
                key = (pr, info.file_size)
                if key > best_key:
                    best, best_key = info.filename, key
            if best:
                img = QImage.fromData(zf.read(best))
                return None if img.isNull() else img
    except Exception as e:  # noqa: BLE001
        log_error(f"zip icon {apk_path}: {e}")
    return None


def parse_apk(local: str) -> Tuple[str, Optional[QImage]]:
    label, img = "", None
    try:
        from pyaxmlparser import APK
        apk = APK(local)
        try:
            label = (apk.get_app_name() or "").strip()
        except Exception:  # noqa: BLE001
            label = ""
        raster = None
        try:
            raster = apk.get_app_icon(max_dpi=640)
        except Exception:  # noqa: BLE001
            pass
        if raster and raster.lower().endswith(RASTER):
            im = QImage.fromData(apk.get_file(raster))
            if not im.isNull():
                img = im
        if img is None:
            try:
                top = apk.get_app_icon()
            except Exception:  # noqa: BLE001
                top = None
            for cand in (top, raster):
                if img is None and cand and cand.lower().endswith(".xml"):
                    with _render_lock:
                        img = _IconRenderer(apk).render(cand, 96)
    except Exception as e:  # noqa: BLE001
        log_error(f"{os.path.basename(local)}: {type(e).__name__}: {e}")
    if label.startswith("@") or label.lower().startswith("resourcetype"):
        label = ""
    if img is None or img.isNull():
        img = _best_zip_icon(local)
    return label, img


# ----------------------------------------------------------------------------
# عمليات التطبيقات
# ----------------------------------------------------------------------------
def freeze(serial: str, pkg: str) -> Tuple[bool, str]:
    r = shell(serial, f"pm disable-user --user 0 {_pkg_ok(pkg)}")
    return ("new state" in r.text.lower() and r.code == 0), r.text


def unfreeze(serial: str, pkg: str) -> Tuple[bool, str]:
    r = shell(serial, f"pm enable {_pkg_ok(pkg)}")
    return ("new state" in r.text.lower() and r.code == 0), r.text


def uninstall(serial: str, pkg: str) -> Tuple[bool, str]:
    r = shell(serial, f"pm uninstall --user 0 {_pkg_ok(pkg)}", 120)
    return ("success" in r.text.lower()), r.text


def force_stop(serial: str, pkg: str) -> Tuple[bool, str]:
    r = shell(serial, f"am force-stop {_pkg_ok(pkg)}")
    return r.code == 0 and not _BAD.search(r.text), r.text


def get_uid(serial: str, pkg: str) -> str:
    r = shell(serial, f"dumpsys package {_pkg_ok(pkg)} | grep userId=", 30)
    m = re.search(r"userId=(\d+)", r.out)
    return m.group(1) if m else ""


def restrict_background(serial: str, pkg: str, on: bool) -> Tuple[bool, str]:
    _pkg_ok(pkg)
    mode = "deny" if on else "allow"
    r1 = shell(serial, f"cmd appops set {pkg} RUN_ANY_IN_BACKGROUND {mode}")
    r2 = shell(serial, f"cmd appops set {pkg} RUN_IN_BACKGROUND {mode}")
    return (_ok_text(r1) or _ok_text(r2)), (r1.text + " " + r2.text).strip()


def block_internet(serial: str, pkg: str) -> Tuple[bool, str]:
    """منع الإنترنت: يجرّب عدة طرق حسب إصدار أندرويد."""
    _pkg_ok(pkg)
    r = shell(serial, f"cmd connectivity set-package-networking-enabled false {pkg}")
    if _ok_text(r):
        return True, "connectivity"
    uid = get_uid(serial, pkg)
    if uid:
        shell(serial, "cmd connectivity set-chain3-enabled true")
        r = shell(serial, f"cmd connectivity set-uid-firewall-rule 3 {uid} deny")
        if _ok_text(r):
            return True, "firewall-chain3"
        r1 = shell(serial, f"cmd netpolicy add restrict-background-blacklist {uid}")
        ok2, _ = restrict_background(serial, pkg, True)
        if _ok_text(r1) or ok2:
            return True, "background-only"
    return False, r.text or "unsupported on this Android version"


def allow_internet(serial: str, pkg: str) -> Tuple[bool, str]:
    _pkg_ok(pkg)
    oks = []
    oks.append(_ok_text(shell(serial, f"cmd connectivity set-package-networking-enabled true {pkg}")))
    uid = get_uid(serial, pkg)
    if uid:
        oks.append(_ok_text(shell(serial, f"cmd connectivity set-uid-firewall-rule 3 {uid} allow")))
        oks.append(_ok_text(shell(serial, f"cmd netpolicy remove restrict-background-blacklist {uid}")))
    restrict_background(serial, pkg, False)
    return True, "ok" if any(oks) else "no active rule"


# قائمة المنع المحلية (تبقى بعد إعادة التشغيل)
def _netblock_file() -> Path:
    return data_dir() / "netblock.json"


def load_netblock(serial: str) -> Set[str]:
    try:
        return set(json.loads(_netblock_file().read_text(encoding="utf-8")).get(serial, []))
    except Exception:  # noqa: BLE001
        return set()


def save_netblock(serial: str, pkgs: Set[str]) -> None:
    f = _netblock_file()
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        data = {}
    data[serial] = sorted(pkgs)
    f.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


# ----------------------------------------------------------------------------
# التثبيت: APK / XAPK / APKS / APKM
# ----------------------------------------------------------------------------
_ABIS = {"arm64_v8a", "armeabi_v7a", "armeabi", "x86", "x86_64", "mips", "mips64"}
_DENS = {"ldpi", "mdpi", "tvdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"}


def _density_bucket(serial: str) -> str:
    try:
        d = int(getprop(serial, "ro.sf.lcd_density") or 0)
    except ValueError:
        d = 0
    for limit, name in ((120, "ldpi"), (160, "mdpi"), (213, "tvdpi"), (240, "hdpi"),
                        (320, "xhdpi"), (480, "xxhdpi")):
        if d and d <= limit:
            return name
    return "xxxhdpi"


def _filter_splits(apks: List[Path], abis: Set[str], dens: str) -> List[Path]:
    keep = []
    for a in apks:
        m = re.search(r"(?:^|[._-])config[._-]([a-z0-9_]+)$", a.stem.lower())
        if m:
            cfg = m.group(1)
            if cfg in _ABIS and cfg not in abis:
                continue
            if cfg in _DENS and cfg != dens:
                continue
        keep.append(a)
    return keep


def _safe_extract(zf: zipfile.ZipFile, dest: Path) -> None:
    root = dest.resolve()
    for m in zf.infolist():
        target = (root / m.filename).resolve()
        if not target.is_relative_to(root):
            continue
        zf.extract(m, root)


def install_package_file(serial: str, path: str, log: Callable[[str], None]) -> Tuple[bool, str]:
    p = Path(path)
    ext = p.suffix.lower()
    if ext == ".apk":
        log(f"adb install -r \"{p.name}\"")
        r = run_adb(["install", "-r", str(p)], serial, timeout=900)
        return ("success" in r.text.lower()), r.text
    if ext not in (".xapk", ".apks", ".apkm", ".zip"):
        return False, "unsupported file type"

    tmp = tempfile.mkdtemp(prefix="frotta_")
    try:
        log(f"extract {p.name}")
        with zipfile.ZipFile(p) as zf:
            _safe_extract(zf, Path(tmp))
        root = Path(tmp)
        apks = sorted(root.rglob("*.apk"))
        if not apks:
            return False, "no APK inside archive"

        universal = [a for a in apks if a.name.lower() == "universal.apk"]
        splits_dir = [a for a in apks if "splits" in [x.lower() for x in a.parts]]
        if universal:
            apks = universal
        elif splits_dir:
            apks = splits_dir

        if len(apks) > 1:
            abis = {a.replace("-", "_") for a in getprop(serial, "ro.product.cpu.abilist").split(",") if a}
            if not abis:
                abis = {getprop(serial, "ro.product.cpu.abi").replace("-", "_")}
            apks = _filter_splits(apks, abis, _density_bucket(serial))

        log(f"adb install-multiple -r ({len(apks)} files)")
        r = run_adb(["install-multiple", "-r"] + [str(a) for a in apks], serial, timeout=1200)
        ok = "success" in r.text.lower()

        obb_root = root / "Android" / "obb"
        if ok and obb_root.is_dir():
            shell(serial, "mkdir -p /sdcard/Android/obb")
            for d in obb_root.iterdir():
                log(f"push OBB {d.name}")
                rr = run_adb(["push", str(d), "/sdcard/Android/obb/"], serial, timeout=1800)
                if rr.code != 0:
                    return True, "installed, but OBB push failed: " + rr.text
        return ok, r.text
    except zipfile.BadZipFile:
        return False, "corrupted archive"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ----------------------------------------------------------------------------
# كشف الإعلانات والنشاط المشبوه
# ----------------------------------------------------------------------------
AD_HINTS = (
    "com.google.android.gms.ads", "com.unity3d.ads", "com.unity3d.services", "com.applovin",
    "com.facebook.ads", "com.mbridge", "com.vungle", "com.ironsource", "com.chartboost",
    "com.startapp", "com.inmobi", "com.adcolony", "com.mopub", "com.bytedance.sdk.openadsdk",
    "com.fyber", "com.tapjoy", "com.smaato", "com.yandex.mobile.ads", "net.pubnative",
    "com.my.target", "AdActivity", "InterstitialActivity", "AudienceNetworkActivity",
    "RewardedVideo", "AdService",
)
OVERLAY_TYPES = {"APPLICATION_OVERLAY", "SYSTEM_ALERT", "SYSTEM_OVERLAY", "2038", "2003", "2010", "2006"}


def foreground_package(serial: str) -> str:
    out = shell(serial, "dumpsys activity activities | grep -E 'topResumedActivity|mResumedActivity'", 30).out
    m = re.search(r"u\d+ ([\w.]+)/", out)
    if not m:
        out = shell(serial, "dumpsys window | grep -E 'mCurrentFocus|mFocusedApp'", 30).out
        m = re.search(r"u\d+ ([\w.]+)/", out)
    return m.group(1) if m else ""


def trusted_packages(serial: str) -> Set[str]:
    trusted: Set[str] = set()
    ime = shell(serial, "settings get secure default_input_method", 15).out.strip()
    if "/" in ime:
        trusted.add(ime.split("/")[0])
    home = shell(serial, "cmd package resolve-activity --brief -a android.intent.action.MAIN "
                         "-c android.intent.category.HOME", 15).out.strip().splitlines()
    if home and "/" in home[-1]:
        trusted.add(home[-1].split("/")[0])
    return trusted


def scan_ads(serial: str, candidates: Set[str]) -> Tuple[List[Dict], str]:
    fg = foreground_package(serial)
    score: Dict[str, int] = {}
    reasons: Dict[str, List[Tuple[str, str]]] = {}
    seen: Set[Tuple[str, str]] = set()

    def add(pkg: str, pts: int, code: str, arg: str = "") -> None:
        if pkg not in candidates or (pkg, code + arg) in seen:
            return
        seen.add((pkg, code + arg))
        score[pkg] = score.get(pkg, 0) + pts
        reasons.setdefault(pkg, []).append((code, arg))

    # 1) نوافذ التراكب (Overlay)
    win = shell(serial, "dumpsys window windows", 45).out
    for blk in re.split(r"\n\s*Window #\d+\s", win)[1:]:
        m = re.search(r"Window\{[0-9a-f]+ u\d+ ([\w.]+)", blk)
        if not m or "mViewVisibility=0x8" in blk:
            continue
        pkg = m.group(1)
        types = set(re.findall(r"\b(?:ty|type)=(\w+)", blk))
        if types & OVERLAY_TYPES:
            if pkg == fg:
                add(pkg, 1, "overlay_fg")
            else:
                add(pkg, 3, "overlay_bg")

    # 2) أنشطة إعلانية (Activities)
    act = shell(serial, "dumpsys activity activities", 45).out
    for m in re.finditer(r"ActivityRecord\{[0-9a-f]+ u\d+ ([\w.]+)/([\w.$]+)", act):
        pkg, cls = m.group(1), m.group(2)
        if any(h in cls for h in AD_HINTS):
            add(pkg, 1 if pkg == fg else 3, "ad_activity", cls.split(".")[-1])

    # 3) خدمات الخلفية (Services)
    svc = shell(serial, "dumpsys activity services", 45).out
    counts: Dict[str, int] = {}
    for blk in svc.split("* ServiceRecord{")[1:]:
        m = re.match(r"[0-9a-f]+ u\d+ ([\w.]+)/([\w.$]+)", blk)
        if not m:
            continue
        pkg, cls = m.group(1), m.group(2)
        if pkg == fg or pkg not in candidates:
            continue
        counts[pkg] = counts.get(pkg, 0) + 1
        short = cls.split(".")[-1]
        if any(h in cls for h in AD_HINTS):
            add(pkg, 2, "ad_service", short)
        if "isForeground=true" in blk[:2500]:
            add(pkg, 1, "fg_service", short)
    for pkg, c in counts.items():
        if c >= 3:
            add(pkg, 1, "many_services", str(c))

    results = [
        {"package": pkg, "score": s, "level": "suspicious" if s >= 3 else "watch",
         "reasons": reasons.get(pkg, []), "foreground": pkg == fg}
        for pkg, s in score.items()
    ]
    results.sort(key=lambda x: -x["score"])
    return results, fg


# ----------------------------------------------------------------------------
# خيوط QThread
# ----------------------------------------------------------------------------
class FuncWorker(QThread):
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, fn: Callable, *args, parent=None) -> None:
        super().__init__(parent)
        self.fn, self.args = fn, args

    def run(self) -> None:
        try:
            self.done.emit(self.fn(*self.args))
        except Exception as e:  # noqa: BLE001
            self.failed.emit(str(e))


class BatchWorker(QThread):
    item = Signal(str, bool, str)
    finished_all = Signal()

    def __init__(self, fn: Callable[[str], Tuple[bool, str]], pkgs: List[str], parent=None) -> None:
        super().__init__(parent)
        self.fn, self.pkgs = fn, list(pkgs)

    def run(self) -> None:
        for p in self.pkgs:
            if self.isInterruptionRequested():
                break
            try:
                ok, msg = self.fn(p)
            except Exception as e:  # noqa: BLE001
                ok, msg = False, str(e)
            self.item.emit(p, bool(ok), str(msg))
        self.finished_all.emit()


class DeviceWatcher(QThread):
    devices_changed = Signal(list)

    def __init__(self, interval: float = 2.5, parent=None) -> None:
        super().__init__(parent)
        self.interval = interval
        self._force = False

    def refresh(self) -> None:
        self._force = True

    def run(self) -> None:
        run_adb(["start-server"], timeout=30)
        last = None
        while not self.isInterruptionRequested():
            devs = list_devices()
            sig = json.dumps(devs, sort_keys=True)
            if sig != last or self._force:
                last, self._force = sig, False
                self.devices_changed.emit(devs)
            for _ in range(int(self.interval * 10)):
                if self.isInterruptionRequested():
                    return
                if self._force:
                    break
                self.msleep(100)


class PackageLoader(QThread):
    packages_ready = Signal(list)
    meta_ready = Signal(str, str, str)
    progress = Signal(int, int)
    failed = Signal(str)
    finished_all = Signal()
    MAX_SIZE = 90 * 1024 * 1024

    def __init__(self, serial: str, kind: str, cache: AppCache, parent=None) -> None:
        super().__init__(parent)
        self.serial, self.kind, self.cache = serial, kind, cache

    def _process(self, app: Dict) -> Optional[Tuple[str, str, str, str]]:
        pkg, path = app["package"], app["path"]
        fd, tmp = tempfile.mkstemp(suffix=".apk", prefix="frotta_")
        os.close(fd)
        try:
            r = run_adb(["pull", path, tmp], self.serial, timeout=240)
            if r.code != 0 or os.path.getsize(tmp) == 0:
                log_error(f"pull failed {pkg}: {r.text[:200]}")
                return None
            label, img = parse_apk(tmp)
            return pkg, path, label, self.cache.save_icon(pkg, img)
        except Exception as e:  # noqa: BLE001
            log_error(f"process {pkg}: {type(e).__name__}: {e}")
            return None
        finally:
            try:
                os.remove(tmp)
            except OSError:
                pass

    def run(self) -> None:
        try:
            pkgs = list_packages(self.serial, self.kind)
            disabled = set(list_disabled(self.serial))
        except Exception as e:  # noqa: BLE001
            self.failed.emit(str(e))
            return
        todo = []
        for p in pkgs:
            e = self.cache.get(p["package"], p["path"])
            p["label"] = e["label"] if e else ""
            p["icon"] = self.cache.icon_path(e)
            p["disabled"] = p["package"] in disabled
            if not e:
                todo.append(p)
        self.packages_ready.emit(pkgs)
        if not todo:
            self.finished_all.emit()
            return

        sizes = remote_sizes(self.serial, [p["path"] for p in todo])
        runnable = []
        for p in todo:
            size = sizes.get(p["path"])
            if size and size > self.MAX_SIZE:
                self.cache.put(p["package"], p["path"], "", "", final=True)
            else:
                runnable.append(p)

        total, done = len(runnable), 0
        self.progress.emit(0, total)
        ex = ThreadPoolExecutor(max_workers=4)
        try:
            futs = [ex.submit(self._process, p) for p in runnable]
            for f in as_completed(futs):
                if self.isInterruptionRequested():
                    for x in futs:
                        x.cancel()
                    break
                done += 1
                self.progress.emit(done, total)
                try:
                    res = f.result()
                except Exception:  # noqa: BLE001
                    continue
                if not res:
                    continue
                pkg, path, label, icon = res
                self.cache.put(pkg, path, label, icon)
                self.meta_ready.emit(pkg, label, str(self.cache.icons / icon) if icon else "")
        finally:
            ex.shutdown(wait=True, cancel_futures=True)
            self.cache.save()
        self.finished_all.emit()


class AdsMonitor(QThread):
    scan_done = Signal(list, str)
    failed = Signal(str)

    def __init__(self, serial: str, interval: int = 6, parent=None) -> None:
        super().__init__(parent)
        self.serial, self.interval = serial, interval

    def run(self) -> None:
        n = 0
        candidates: Set[str] = set()
        while not self.isInterruptionRequested():
            try:
                if n % 10 == 0:
                    third = {p["package"] for p in list_packages(self.serial, "user")}
                    candidates = third - trusted_packages(self.serial)
                results, fg = scan_ads(self.serial, candidates)
                self.scan_done.emit(results, fg)
            except Exception as e:  # noqa: BLE001
                self.failed.emit(str(e))
            n += 1
            for _ in range(self.interval * 10):
                if self.isInterruptionRequested():
                    return
                self.msleep(100)


class InstallWorker(QThread):
    log = Signal(str)
    item_started = Signal(str)
    item_done = Signal(str, bool, str)
    finished_all = Signal()

    def __init__(self, serial: str, files: List[str], parent=None) -> None:
        super().__init__(parent)
        self.serial, self.files = serial, list(files)

    def run(self) -> None:
        for f in self.files:
            if self.isInterruptionRequested():
                break
            self.item_started.emit(f)
            try:
                ok, msg = install_package_file(self.serial, f, self.log.emit)
            except Exception as e:  # noqa: BLE001
                ok, msg = False, str(e)
            self.item_done.emit(f, ok, msg)
        self.finished_all.emit()
