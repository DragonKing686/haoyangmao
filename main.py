#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
注册管理台 — PyQt5 桌面控制台
三个标签页：付费代理注册 / 免费代理注册 / 单次注册(HTTP模式)
"""

import sys
import os
import re
import logging
import threading
import time

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTabWidget,
    QVBoxLayout, QHBoxLayout, QFormLayout,
    QGroupBox, QLabel, QLineEdit, QSpinBox, QCheckBox,
    QPushButton, QTextEdit, QProgressBar,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QSplitter, QMessageBox, QScrollArea, QFrame,
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QColor, QTextCursor, QTextCharFormat, QFont

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ─── 日志颜色 ────────────────────────────────────────────────────────────────
LOG_COLORS = {
    logging.DEBUG:    "#7c858c",
    logging.INFO:     "#abb2bf",
    logging.WARNING:  "#e5c07b",
    logging.ERROR:    "#e06c75",
    logging.CRITICAL: "#ff79c6",
}

# ─── 全局样式表（深色主题） ──────────────────────────────────────────────────
STYLESHEET = """
QMainWindow, QDialog { background: #1e1e1e; }
QWidget {
    background: #1e1e1e;
    color: #abb2bf;
    font-family: "Microsoft YaHei UI", "Consolas", "Segoe UI", sans-serif;
    font-size: 13px;
}
QTabWidget::pane { border: 1px solid #3e4451; background: #21252b; }
QTabBar::tab {
    background: #282c34; color: #636d83;
    padding: 9px 24px; border: 1px solid #3e4451;
    border-bottom: none; margin-right: 2px;
}
QTabBar::tab:selected { background: #1e1e1e; color: #d7dae0; border-bottom: 2px solid #528bff; }
QTabBar::tab:hover:!selected { background: #2c313c; color: #9da5b4; }
QGroupBox {
    border: 1px solid #3e4451; border-radius: 5px;
    margin-top: 10px; padding: 8px 8px 8px 8px;
    color: #61afef; font-weight: bold;
}
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 6px; }
QLineEdit, QSpinBox {
    background: #2c313c; border: 1px solid #4b5263;
    border-radius: 4px; padding: 5px 9px;
    color: #abb2bf; min-height: 24px;
}
QLineEdit:focus, QSpinBox:focus { border-color: #528bff; }
QSpinBox::up-button, QSpinBox::down-button { width: 18px; background: #3e4451; border: none; }
QSpinBox::up-arrow { image: none; border-left: 4px solid transparent; border-right: 4px solid transparent; border-bottom: 6px solid #9da5b4; margin: 2px; }
QSpinBox::down-arrow { image: none; border-left: 4px solid transparent; border-right: 4px solid transparent; border-top: 6px solid #9da5b4; margin: 2px; }
QCheckBox { color: #abb2bf; spacing: 7px; }
QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid #4b5263; border-radius: 3px; background: #2c313c; }
QCheckBox::indicator:checked { background: #528bff; border-color: #528bff; }
QPushButton {
    background: #0d6fbf; color: #fff; border: none;
    border-radius: 5px; padding: 8px 22px; font-weight: bold; min-width: 100px;
}
QPushButton:hover { background: #1e8bd4; }
QPushButton:pressed { background: #0a5899; }
QPushButton:disabled { background: #3e4451; color: #636d83; }
QPushButton#stopBtn { background: #9e2a2b; }
QPushButton#stopBtn:hover { background: #be3233; }
QPushButton#stopBtn:disabled { background: #3e4451; color: #636d83; }
QPushButton#clearBtn {
    background: #2c313c; border: 1px solid #4b5263;
    color: #9da5b4; font-weight: normal;
    padding: 4px 14px; min-width: 60px;
}
QPushButton#clearBtn:hover { background: #3e4451; }
QTextEdit {
    background: #1a1e24; border: 1px solid #3e4451;
    border-radius: 4px; color: #abb2bf;
}
QProgressBar {
    border: 1px solid #4b5263; border-radius: 5px;
    background: #2c313c; text-align: center;
    color: #fff; font-weight: bold; height: 22px;
}
QProgressBar::chunk { background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #528bff,stop:1 #61afef); border-radius: 4px; }
QTableWidget { background: #21252b; border: 1px solid #3e4451; gridline-color: #3e4451; }
QHeaderView::section {
    background: #2c313c; border: none;
    border-right: 1px solid #3e4451; border-bottom: 1px solid #3e4451;
    padding: 6px 8px; color: #61afef; font-weight: bold;
}
QTableWidget::item { padding: 5px 8px; }
QTableWidget::item:selected { background: #264f78; }
QScrollBar:vertical { background: #21252b; width: 10px; border-radius: 5px; }
QScrollBar::handle:vertical { background: #4b5263; border-radius: 5px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollArea { border: none; }
QSplitter::handle { background: #3e4451; }
QLabel { color: #abb2bf; }
QLabel#statusLabel { color: #56b6c2; font-weight: bold; font-size: 12px; }
QLabel#warnLabel  { color: #e5c07b; }
QLabel#successLabel { color: #98c379; font-weight: bold; }
QLabel#failLabel    { color: #e06c75; font-weight: bold; }
"""

# ─── 失败原因分类规则 ────────────────────────────────────────────────────────
_FAIL_PATTERNS = [
    ("代理不可用",    [
        r"test_proxy.*fail", r"连接.*失败", r"connection.*error", r"timed out",
        r"代理.*fail", r"proxy.*unavail", r"proxyerror", r"代理测试失败",
    ]),
    ("Turnstile超时", [
        r"turnstile", r"token.*fail", r"验证.*超时", r"cf-chl",
        r"wait_for_turnstile.*timeout", r"turnstile.*token",
    ]),
    ("IP已使用",      [r"ip.*used", r"is_ip_used", r"already.*used", r"ip已使用"]),
    ("注册请求失败",  [
        r"register.*fail", r"注册失败", r"submit.*fail",
        r"提交.*失败", r"registration.*failed",
    ]),
    ("浏览器异常",    [
        r"webdriverexception", r"创建浏览器失败", r"driver.*error",
        r"chrome.*crash", r"session.*not.*created", r"browser.*error",
    ]),
    ("代理获取失败",  [
        r"获取.*代理.*失败", r"fetch.*proxy.*fail",
        r"proxy.*api.*fail", r"no.*proxy.*available",
    ]),
]


def classify_failure(msg):
    """Returns failure category string, or None if not a failure."""
    m = msg.lower()
    for name, patterns in _FAIL_PATTERNS:
        for p in patterns:
            if re.search(p, m):
                return name
    return None


# ─── GuiLogHandler ──────────────────────────────────────────────────────────
class GuiLogHandler(logging.Handler):
    """Routes log records to a Qt signal callback."""

    def __init__(self, callback):
        super().__init__()
        self._cb = callback
        self.setFormatter(
            logging.Formatter(
                "%(asctime)s %(levelname)-8s %(message)s",
                datefmt="%H:%M:%S",
            )
        )

    def emit(self, record):
        try:
            self._cb(self.format(record), record.levelno)
        except Exception:
            pass


# ─── Worker Threads ──────────────────────────────────────────────────────────

class PaidWorkerThread(QThread):
    """Runs paid_proxy_register.run_auto_register() in background."""

    log_sig      = pyqtSignal(str, int)   # (formatted_msg, levelno)
    progress_sig = pyqtSignal(int, int)   # (success_count, fail_count)
    status_sig   = pyqtSignal(str)
    finished_sig = pyqtSignal(int)        # total_success

    def __init__(self, config):
        super().__init__()
        self.config = config
        self._stop  = threading.Event()
        self._suc   = 0
        self._fail  = 0

    # noinspection PyUnresolvedReferences
    def run(self):
        import paid_proxy_register as ppr
        cfg = self.config

        # Apply UI config to module globals before creating any instance
        ppr.REGISTER_URL   = cfg["register_url"]
        ppr.PASSWORD       = cfg["password"]
        ppr.PROXY_API_BASE = cfg["proxy_api_base"]
        ppr.AUTH_KEY       = cfg["auth_key"]
        ppr.AUTH_PWD       = cfg["auth_pwd"]
        ppr.CHROME_BIN     = cfg["chrome_bin"]
        ppr._shared_registrar = None   # force re-creation with new config

        handler = GuiLogHandler(self._emit_log)
        ppr.logger.addHandler(handler)

        stop = self._stop
        me   = self

        # Patch save_account → count successes
        orig_save = ppr.PaidProxyRegister.save_account

        def _save(self_obj, username, password, proxy, extra_info=None):
            orig_save(self_obj, username, password, proxy, extra_info)
            me._suc += 1
            me.progress_sig.emit(me._suc, me._fail)

        ppr.PaidProxyRegister.save_account = _save

        # Patch _single_register_task → honour stop flag + count failures
        orig_task = ppr.PaidProxyRegister._single_register_task

        def _task(self_obj, task_id, headless):
            if stop.is_set():
                return False
            result = orig_task(self_obj, task_id, headless)
            if not result:
                me._fail += 1
                me.progress_sig.emit(me._suc, me._fail)
            return result

        ppr.PaidProxyRegister._single_register_task = _task

        try:
            self.status_sig.emit("运行中")
            reg = ppr.PaidProxyRegister()
            reg.run_auto_register(
                target_count=cfg["target_count"],
                headless=cfg["headless"],
                max_workers=cfg["max_workers"],
            )
        except Exception as e:
            self._emit_log(f"运行异常: {e}", logging.CRITICAL)
        finally:
            ppr.logger.removeHandler(handler)
            ppr.PaidProxyRegister.save_account          = orig_save
            ppr.PaidProxyRegister._single_register_task = orig_task
            self.status_sig.emit("已完成")
            self.finished_sig.emit(self._suc)

    def _emit_log(self, msg, lvl):
        self.log_sig.emit(msg, lvl)

    def stop(self):
        self._stop.set()
        self.status_sig.emit("正在停止…")
        me = self

        def _force():
            for _ in range(20):
                time.sleep(1)
                if not me.isRunning():
                    return
            if me.isRunning():
                me.terminate()

        threading.Thread(target=_force, daemon=True).start()


class FreeWorkerThread(QThread):
    """Runs free_proxy_register.run() in background."""

    log_sig      = pyqtSignal(str, int)
    progress_sig = pyqtSignal(int, int)
    status_sig   = pyqtSignal(str)
    finished_sig = pyqtSignal(int)

    def __init__(self, config):
        super().__init__()
        self.config = config
        self._stop  = threading.Event()
        self._suc   = 0
        self._fail  = 0

    def run(self):
        import free_proxy_register as fpr
        import paid_proxy_register as ppr
        cfg = self.config

        fpr.TEST_URL           = cfg["test_url"]
        fpr.PROXY_TEST_WORKERS = cfg["test_workers"]
        fpr.PROXY_TEST_TIMEOUT = cfg["test_timeout"]
        ppr.REGISTER_URL       = cfg.get("register_url", ppr.REGISTER_URL)
        ppr.PASSWORD           = cfg.get("password",     ppr.PASSWORD)
        ppr._shared_registrar  = None

        h1 = GuiLogHandler(self._emit_log)
        h2 = GuiLogHandler(self._emit_log)
        fpr.logger.addHandler(h1)
        ppr.logger.addHandler(h2)

        stop = self._stop
        me   = self

        # Patch the module-level register_with_proxy name in fpr namespace.
        # do_register() inside fpr.run() resolves this as a global → patch works.
        orig_rwp = fpr.register_with_proxy

        def _rwp(proxy, headless=False, use_auth=False):
            if stop.is_set():
                return False
            ok = orig_rwp(proxy, headless=headless, use_auth=use_auth)
            if ok:
                me._suc += 1
            else:
                me._fail += 1
            me.progress_sig.emit(me._suc, me._fail)
            return ok

        fpr.register_with_proxy = _rwp

        try:
            self.status_sig.emit("运行中")
            fpr.run(
                target_count=cfg["target_count"],
                headless=cfg.get("headless", False),
                register_workers=cfg["register_workers"],
            )
        except Exception as e:
            self._emit_log(f"运行异常: {e}", logging.CRITICAL)
        finally:
            fpr.logger.removeHandler(h1)
            ppr.logger.removeHandler(h2)
            fpr.register_with_proxy = orig_rwp
            self.status_sig.emit("已完成")
            self.finished_sig.emit(self._suc)

    def _emit_log(self, msg, lvl):
        self.log_sig.emit(msg, lvl)

    def stop(self):
        self._stop.set()
        self.status_sig.emit("正在停止…")
        me = self

        def _force():
            for _ in range(20):
                time.sleep(1)
                if not me.isRunning():
                    return
            if me.isRunning():
                me.terminate()

        threading.Thread(target=_force, daemon=True).start()


class SingleWorkerThread(QThread):
    """Runs auto_register.AutoRegister.register_single_account() in background."""

    log_sig      = pyqtSignal(str, int)
    progress_sig = pyqtSignal(int, int)
    status_sig   = pyqtSignal(str)
    finished_sig = pyqtSignal(int)

    def __init__(self, config):
        super().__init__()
        self.config = config
        self._stop  = threading.Event()
        self._suc   = 0
        self._fail  = 0

    def run(self):
        import auto_register as ar
        cfg = self.config

        ar.Config.REGISTER_URL     = cfg["register_url"]
        ar.Config.PASSWORD_DEFAULT = cfg["password"]
        ar.Config.TEST_TIMEOUT     = cfg["test_timeout"]

        handler = GuiLogHandler(self._emit_log)
        ar.logger.addHandler(handler)

        try:
            self.status_sig.emit("运行中")
            reg   = ar.AutoRegister()
            count = cfg["count"]

            self._emit_log("正在构建免费代理池，请稍候…", logging.INFO)
            reg.proxy_pool.build_proxy_pool()

            valid = len(reg.proxy_pool.valid_proxies)
            if valid == 0:
                self._emit_log(
                    "⚠ 未找到有效代理，将尝试无代理直连（大概率失败）",
                    logging.WARNING,
                )
            else:
                self._emit_log(f"✅ 代理池就绪，共 {valid} 个有效代理", logging.INFO)

            for i in range(count):
                if self._stop.is_set():
                    self._emit_log("用户请求停止，退出循环", logging.WARNING)
                    break
                self._emit_log(f"── [{i + 1}/{count}] 开始注册账号 ──", logging.INFO)
                ok = reg.register_single_account()
                if ok:
                    self._suc += 1
                else:
                    self._fail += 1
                self.progress_sig.emit(self._suc, self._fail)

        except Exception as e:
            self._emit_log(f"运行异常: {e}", logging.CRITICAL)
        finally:
            ar.logger.removeHandler(handler)
            self.status_sig.emit("已完成")
            self.finished_sig.emit(self._suc)

    def _emit_log(self, msg, lvl):
        self.log_sig.emit(msg, lvl)

    def stop(self):
        self._stop.set()
        self.status_sig.emit("正在停止…")
        me = self

        def _force():
            for _ in range(8):
                time.sleep(1)
                if not me.isRunning():
                    return
            if me.isRunning():
                me.terminate()

        threading.Thread(target=_force, daemon=True).start()


# ─── LogViewer ──────────────────────────────────────────────────────────────
class LogViewer(QTextEdit):
    """Read-only, colour-coded log display widget."""

    def __init__(self):
        super().__init__()
        self.setReadOnly(True)
        self.setFont(QFont("Consolas", 11))
        self.document().setMaximumBlockCount(4000)

    def append_log(self, msg, levelno=logging.INFO):
        color   = LOG_COLORS.get(levelno, "#abb2bf")
        cursor  = self.textCursor()
        cursor.movePosition(QTextCursor.End)
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(color))
        cursor.insertText(msg + "\n", fmt)
        self.setTextCursor(cursor)
        self.ensureCursorVisible()


# ─── RegisterTab base class ──────────────────────────────────────────────────
class RegisterTab(QWidget):
    """
    Base class providing the common UI layout:
      - Scrollable config form (subclass fills via _setup_config)
      - Start / Stop controls
      - Progress bar + counters
      - Colour-coded log viewer
      - Failure-reason classification table
    """

    def __init__(self):
        super().__init__()
        self._worker     = None
        self._fail_stats = {}
        self._init_ui()

    # ── UI construction ──────────────────────────────────────────────────────
    def _init_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(6)
        root.setContentsMargins(8, 8, 8, 8)

        # ── Config group ────────────────────────────────────────────────────
        config_box = QGroupBox("配置")
        config_box_layout = QVBoxLayout(config_box)
        config_box_layout.setContentsMargins(4, 4, 4, 4)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMaximumHeight(230)
        scroll.setFrameShape(QFrame.NoFrame)

        inner = QWidget()
        self._form = QFormLayout(inner)
        self._form.setHorizontalSpacing(14)
        self._form.setVerticalSpacing(7)
        self._form.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self._setup_config()          # subclass adds rows here

        scroll.setWidget(inner)
        config_box_layout.addWidget(scroll)
        root.addWidget(config_box)

        # ── Control row ─────────────────────────────────────────────────────
        ctrl = QHBoxLayout()
        ctrl.setSpacing(10)
        self._start_btn = QPushButton("▶   一键启动")
        self._stop_btn  = QPushButton("■   停 止")
        self._stop_btn.setObjectName("stopBtn")
        self._stop_btn.setEnabled(False)
        self._status_lbl = QLabel("状态：空闲")
        self._status_lbl.setObjectName("statusLabel")

        ctrl.addWidget(self._start_btn)
        ctrl.addWidget(self._stop_btn)
        ctrl.addSpacing(16)
        ctrl.addWidget(self._status_lbl)
        ctrl.addStretch()
        root.addLayout(ctrl)

        # ── Progress group ───────────────────────────────────────────────────
        prog_box = QGroupBox("进度")
        prog_vbox = QVBoxLayout(prog_box)
        prog_vbox.setSpacing(6)

        self._progress_bar = QProgressBar()
        self._progress_bar.setValue(0)
        self._progress_bar.setFormat("0 / 0")
        prog_vbox.addWidget(self._progress_bar)

        counters = QHBoxLayout()
        self._suc_lbl  = QLabel("✅  成功：0")
        self._suc_lbl.setObjectName("successLabel")
        self._fail_lbl = QLabel("❌  失败：0")
        self._fail_lbl.setObjectName("failLabel")
        for lbl in [self._suc_lbl, self._fail_lbl]:
            lbl.setMinimumWidth(130)
            counters.addWidget(lbl)
        counters.addStretch()
        prog_vbox.addLayout(counters)
        root.addWidget(prog_box)

        # ── Log + failure stats splitter ─────────────────────────────────────
        splitter = QSplitter(Qt.Horizontal)

        # Left: log viewer
        log_box = QGroupBox("实时日志")
        log_vbox = QVBoxLayout(log_box)
        log_vbox.setSpacing(4)

        log_toolbar = QHBoxLayout()
        log_toolbar.addStretch()
        clear_log_btn = QPushButton("清空日志")
        clear_log_btn.setObjectName("clearBtn")
        clear_log_btn.clicked.connect(lambda: self._log_view.clear())
        log_toolbar.addWidget(clear_log_btn)
        log_vbox.addLayout(log_toolbar)

        self._log_view = LogViewer()
        log_vbox.addWidget(self._log_view)

        # Right: failure stats
        stats_box = QGroupBox("失败原因归总")
        stats_vbox = QVBoxLayout(stats_box)
        stats_vbox.setSpacing(4)

        self._fail_table = QTableWidget(0, 2)
        self._fail_table.setHorizontalHeaderLabels(["原因类型", "次数"])
        self._fail_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self._fail_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Fixed)
        self._fail_table.setColumnWidth(1, 60)
        self._fail_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self._fail_table.verticalHeader().setVisible(False)
        self._fail_table.setSelectionBehavior(QTableWidget.SelectRows)
        stats_vbox.addWidget(self._fail_table)

        clear_stats_btn = QPushButton("清空统计")
        clear_stats_btn.setObjectName("clearBtn")
        clear_stats_btn.clicked.connect(self._clear_stats)
        stats_vbox.addWidget(clear_stats_btn)

        splitter.addWidget(log_box)
        splitter.addWidget(stats_box)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([740, 240])
        root.addWidget(splitter, stretch=1)

        # ── Button connections ───────────────────────────────────────────────
        self._start_btn.clicked.connect(self._on_start)
        self._stop_btn.clicked.connect(self._on_stop)

    # ── Subclass interface ───────────────────────────────────────────────────
    def _setup_config(self):
        """Override to add QFormLayout rows via _add_row()."""

    def get_config(self):
        """Override to return a dict of config values from the form."""
        return {}

    def create_worker(self, config):
        """Override to return the appropriate QThread subclass."""
        raise NotImplementedError

    def get_target_count(self, config):
        return config.get("target_count", 1)

    # ── Helper for subclasses ────────────────────────────────────────────────
    def _add_row(self, label_text, widget, tooltip=""):
        lbl = QLabel(label_text)
        if tooltip:
            widget.setToolTip(tooltip)
            lbl.setToolTip(tooltip)
        self._form.addRow(lbl, widget)
        return widget

    def _add_widget_row(self, widget):
        """Add a widget spanning both columns (e.g. a warning label or checkbox)."""
        self._form.addRow(widget)

    # ── Slots ────────────────────────────────────────────────────────────────
    def _on_start(self):
        if self._worker and self._worker.isRunning():
            QMessageBox.warning(self, "提示", "任务正在运行中，请先停止当前任务。")
            return

        # Reset state
        self._fail_stats = {}
        self._suc_lbl.setText("✅  成功：0")
        self._fail_lbl.setText("❌  失败：0")
        self._fail_table.setRowCount(0)
        self._log_view.clear()

        try:
            config = self.get_config()
        except ValueError as exc:
            QMessageBox.critical(self, "配置错误", str(exc))
            return

        target = self.get_target_count(config)
        self._progress_bar.setRange(0, max(1, target))
        self._progress_bar.setValue(0)
        self._progress_bar.setFormat(f"0 / {target}")

        self._worker = self.create_worker(config)
        self._worker.log_sig.connect(self._on_log)
        self._worker.progress_sig.connect(self._on_progress)
        self._worker.status_sig.connect(self._on_status)
        self._worker.finished_sig.connect(self._on_finished)
        self._worker.start()

        self._start_btn.setEnabled(False)
        self._stop_btn.setEnabled(True)

    def _on_stop(self):
        if self._worker:
            self._worker.stop()
        self._stop_btn.setEnabled(False)

    def _on_log(self, msg, levelno):
        self._log_view.append_log(msg, levelno)
        # Classify failures from WARNING and above
        if levelno >= logging.WARNING:
            cat = classify_failure(msg)
            if cat:
                self._fail_stats[cat] = self._fail_stats.get(cat, 0) + 1
                self._refresh_fail_table()

    def _on_progress(self, suc, fail):
        self._suc_lbl.setText(f"✅  成功：{suc}")
        self._fail_lbl.setText(f"❌  失败：{fail}")
        target = self._progress_bar.maximum()
        self._progress_bar.setValue(min(suc, target))
        self._progress_bar.setFormat(f"{suc} / {target}")

    def _on_status(self, s):
        self._status_lbl.setText(f"状态：{s}")

    def _on_finished(self, count):
        self._start_btn.setEnabled(True)
        self._stop_btn.setEnabled(False)
        self._status_lbl.setText(f"状态：已完成（成功 {count} 个）")
        self._log_view.append_log(
            f"══════ 任务结束，共成功注册 {count} 个账号 ══════",
            logging.INFO,
        )

    def _refresh_fail_table(self):
        self._fail_table.setRowCount(0)
        for cat, cnt in sorted(self._fail_stats.items(), key=lambda x: -x[1]):
            row = self._fail_table.rowCount()
            self._fail_table.insertRow(row)
            self._fail_table.setItem(row, 0, QTableWidgetItem(cat))
            item = QTableWidgetItem(str(cnt))
            item.setTextAlignment(Qt.AlignCenter)
            self._fail_table.setItem(row, 1, item)

    def _clear_stats(self):
        self._fail_stats = {}
        self._fail_table.setRowCount(0)


# ─── PaidProxyTab ────────────────────────────────────────────────────────────
class PaidProxyTab(RegisterTab):
    """付费代理（青果网络）自动注册标签页。"""

    def _setup_config(self):
        self._url_input = QLineEdit("https://free.supxh.xin/register?code=JTWW7J")
        self._pwd_input = QLineEdit("Abc123456!")
        self._api_input = QLineEdit("https://share.proxy.qg.net/get")
        self._key_input = QLineEdit("6DF1F065")
        self._auth_input = QLineEdit("4107A64F2843")
        self._chrome_input = QLineEdit(
            r"C:\Program Files\Google\Chrome\Application\chrome.exe"
        )

        self._target_spin = QSpinBox()
        self._target_spin.setRange(1, 9999)
        self._target_spin.setValue(100)

        self._workers_spin = QSpinBox()
        self._workers_spin.setRange(1, 20)
        self._workers_spin.setValue(3)

        self._headless_chk = QCheckBox("启用无头模式（不显示浏览器窗口，后台静默运行）")

        self._add_row("注册 URL：",   self._url_input,
                      "目标注册页面地址，含邀请码参数")
        self._add_row("账号密码：",   self._pwd_input,
                      "所有注册账号使用的统一密码")
        self._add_row("代理 API：",   self._api_input,
                      "青果付费代理 API 地址")
        self._add_row("AUTH KEY：",   self._key_input,
                      "青果代理认证 Key")
        self._add_row("AUTH PWD：",   self._auth_input,
                      "青果代理认证密码")
        self._add_row("Chrome 路径：", self._chrome_input,
                      r"Chrome 可执行文件完整路径（默认 C:\Program Files\Google\Chrome\Application\chrome.exe）")
        self._add_row("目标数量：",   self._target_spin,
                      "需要成功注册的账号数量")
        self._add_row("并发线程：",   self._workers_spin,
                      "同时运行的注册浏览器数量（推荐 2–5）")
        self._add_widget_row(self._headless_chk)

    def get_config(self):
        url = self._url_input.text().strip()
        if not url:
            raise ValueError("注册 URL 不能为空")
        return {
            "register_url":   url,
            "password":       self._pwd_input.text().strip(),
            "proxy_api_base": self._api_input.text().strip(),
            "auth_key":       self._key_input.text().strip(),
            "auth_pwd":       self._auth_input.text().strip(),
            "chrome_bin":     self._chrome_input.text().strip(),
            "target_count":   self._target_spin.value(),
            "max_workers":    self._workers_spin.value(),
            "headless":       self._headless_chk.isChecked(),
        }

    def create_worker(self, config):
        return PaidWorkerThread(config)


# ─── FreeProxyTab ────────────────────────────────────────────────────────────
class FreeProxyTab(RegisterTab):
    """免费代理（公开代理池）自动注册标签页。"""

    def _setup_config(self):
        self._test_url_input = QLineEdit("https://free.supxh.xin/register")
        self._reg_url_input  = QLineEdit("https://free.supxh.xin/register?code=JTWW7J")
        self._pwd_input      = QLineEdit("Abc123456!")

        self._target_spin = QSpinBox()
        self._target_spin.setRange(1, 9999)
        self._target_spin.setValue(100)

        self._reg_workers_spin = QSpinBox()
        self._reg_workers_spin.setRange(1, 20)
        self._reg_workers_spin.setValue(3)

        self._test_workers_spin = QSpinBox()
        self._test_workers_spin.setRange(1, 300)
        self._test_workers_spin.setValue(80)

        self._timeout_spin = QSpinBox()
        self._timeout_spin.setRange(1, 120)
        self._timeout_spin.setValue(10)
        self._timeout_spin.setSuffix(" 秒")

        self._headless_chk = QCheckBox("启用无头模式（不显示浏览器窗口）")

        self._add_row("代理测试 URL：",  self._test_url_input,
                      "用于验证免费代理连通性的目标地址")
        self._add_row("注册 URL：",      self._reg_url_input,
                      "目标注册页面地址（含邀请码）")
        self._add_row("账号密码：",      self._pwd_input,
                      "所有注册账号使用的统一密码")
        self._add_row("目标数量：",      self._target_spin,
                      "需要成功注册的账号数量")
        self._add_row("注册并发数：",    self._reg_workers_spin,
                      "同时打开的注册浏览器数量")
        self._add_row("代理测试并发：",  self._test_workers_spin,
                      "并发测试代理连通性的线程数（越高越快，但消耗更多资源）")
        self._add_row("测试超时：",      self._timeout_spin,
                      "单次代理连通性测试的最大等待时间")
        self._add_widget_row(self._headless_chk)

    def get_config(self):
        return {
            "test_url":        self._test_url_input.text().strip(),
            "register_url":    self._reg_url_input.text().strip(),
            "password":        self._pwd_input.text().strip(),
            "target_count":    self._target_spin.value(),
            "register_workers":self._reg_workers_spin.value(),
            "test_workers":    self._test_workers_spin.value(),
            "test_timeout":    self._timeout_spin.value(),
            "headless":        self._headless_chk.isChecked(),
        }

    def create_worker(self, config):
        return FreeWorkerThread(config)


# ─── SingleRegisterTab ───────────────────────────────────────────────────────
class SingleRegisterTab(RegisterTab):
    """单次注册（HTTP 直连模式）标签页，基于 auto_register.py。"""

    def _setup_config(self):
        warn = QLabel(
            "⚠  此模式使用 HTTP 直连注册，不走浏览器，无法通过 Cloudflare Turnstile 人机验证。\n"
            "   适用于对目标站无验证保护时的批量测试，或作为代理池可用性检验工具。"
        )
        warn.setObjectName("warnLabel")
        warn.setWordWrap(True)
        warn.setContentsMargins(0, 0, 0, 6)
        self._add_widget_row(warn)

        self._url_input = QLineEdit("https://free.supxh.xin/register?code=JTWW7J")
        self._pwd_input = QLineEdit("Abc123456!")

        self._count_spin = QSpinBox()
        self._count_spin.setRange(1, 9999)
        self._count_spin.setValue(1)

        self._timeout_spin = QSpinBox()
        self._timeout_spin.setRange(1, 60)
        self._timeout_spin.setValue(8)
        self._timeout_spin.setSuffix(" 秒")

        self._proxy_threads_spin = QSpinBox()
        self._proxy_threads_spin.setRange(1, 100)
        self._proxy_threads_spin.setValue(10)

        self._add_row("注册 URL：",     self._url_input,
                      "目标注册接口地址")
        self._add_row("账号密码：",     self._pwd_input,
                      "统一密码")
        self._add_row("注册数量：",     self._count_spin,
                      "顺序尝试注册的账号数量")
        self._add_row("代理超时：",     self._timeout_spin,
                      "代理可用性测试超时时间")
        self._add_row("代理验证并发：", self._proxy_threads_spin,
                      "同时验证代理可用性的线程数")

    def get_config(self):
        return {
            "register_url":  self._url_input.text().strip(),
            "password":      self._pwd_input.text().strip(),
            "count":         self._count_spin.value(),
            "target_count":  self._count_spin.value(),
            "test_timeout":  self._timeout_spin.value(),
        }

    def create_worker(self, config):
        return SingleWorkerThread(config)

    def get_target_count(self, config):
        return config.get("count", 1)


# ─── MainWindow ──────────────────────────────────────────────────────────────
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("注册管理台  v1.0")
        self.resize(1150, 820)
        self.setMinimumSize(900, 650)
        self._init_ui()

    def _init_ui(self):
        tabs = QTabWidget()
        tabs.setTabPosition(QTabWidget.North)
        tabs.setDocumentMode(True)

        tabs.addTab(PaidProxyTab(),    "  💳  付费代理注册  ")
        tabs.addTab(FreeProxyTab(),    "  🆓  免费代理注册  ")
        tabs.addTab(SingleRegisterTab(), "  🔧  单次注册(HTTP)  ")

        self.setCentralWidget(tabs)

    def closeEvent(self, event):
        """Warn user if any worker is still running."""
        # Find all RegisterTab instances
        tabs_widget = self.centralWidget()
        running = []
        for i in range(tabs_widget.count()):
            tab = tabs_widget.widget(i)
            if isinstance(tab, RegisterTab) and tab._worker and tab._worker.isRunning():
                running.append(tabs_widget.tabText(i).strip())

        if running:
            reply = QMessageBox.question(
                self,
                "任务仍在运行",
                f"以下标签页仍有任务在运行：\n{', '.join(running)}\n\n确认强制退出？",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if reply == QMessageBox.No:
                event.ignore()
                return

        event.accept()


# ─── Entry Point ─────────────────────────────────────────────────────────────
def main():
    # Change to script directory so all relative paths in child scripts work
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    app = QApplication(sys.argv)
    app.setStyleSheet(STYLESHEET)
    app.setApplicationName("注册管理台")
    app.setOrganizationName("haoyangmao")

    win = MainWindow()
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
