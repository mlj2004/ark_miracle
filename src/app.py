import sys

if __name__ == "__main__" and "--self-test" in sys.argv:
    import faulthandler
    import os

    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    diagnostic = open("self-test.log", "w", encoding="utf-8", buffering=1)
    faulthandler.enable(file=diagnostic)
    print("Starting", file=diagnostic)

from reader import ROOT, USER_DIR, Image, Reader, SAMPLE, game, crops
import live
import json, time, threading
from pathlib import Path
from PyQt5 import QtCore
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import (
    QApplication,
    QWidget,
    QListWidget,
    QListWidgetItem,
    QFileDialog,
)

import frontend

# PyQt5 wheels may lose non-ASCII characters in the auto-detected plugin path.
plugins = Path(QtCore.__file__).parent / "Qt5" / "plugins"
if plugins.is_dir():
    QtCore.QCoreApplication.addLibraryPath(str(plugins))

DB = json.loads((ROOT / "data/catalog.json").read_text(encoding="utf8"))
CONFIG = USER_DIR / "settings.json"


class App(QWidget):
    info = pyqtSignal(int, object, object, bool, float)
    finish = pyqtSignal(str)
    waiting = pyqtSignal(str)
    funds_read = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("卫戍协议   /   调度中心检索")
        self.resize(910, 720)
        self.rate_samples = []
        self.reader = Reader()
        self.win = None
        self.active = False
        self.stop = threading.Event()
        cfg = json.loads(CONFIG.read_text(encoding="utf8")) if CONFIG.exists() else {}
        self.presets = cfg.get("presets", {})
        self.chosen = set(cfg.get("names", []))
        self.image = None
        self.resources = set(cfg.get("resources", [])) & self.chosen
        frontend.setup(self, cfg, DB)
        self.funds_read.connect(self.display_funds)
        self.info.connect(self.display_scan)
        self.last_reason = ""
        self.finish.connect(self.finished)
        self.waiting.connect(self.show_wait)
        self.populate()
        if (ROOT / "reference.jpg").is_file():
            self.image = game(Image.open(ROOT / "reference.jpg"))
        else:
            self.status.setText("请先选择目标，点击实机预览核对商品")
        self.preview()
        self.old = set()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.keys)
        self.timer.start(20)

    def layout_values(self):
        return tuple(w.value() for w in self.fields)

    def plan(self):
        return dict(
            names=sorted(self.chosen),
            resources=sorted(self.resources & self.chosen),
            threshold=self.threshold.value(),
            conditional=self.conditional.isChecked(),
        )

    def save(self):
        state = dict(
            presets=self.presets,
            current_preset=self.preset.currentText().strip(),
            **self.plan(),
            layout=self.layout_values(),
            delay=self.delay.value(),
        )
        CONFIG.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf8")

    def save_preset(self):
        name = self.preset.currentText().strip()
        if name:
            self.presets[name] = self.plan()
            if self.preset.findText(name) < 0:
                self.preset.addItem(name)
            self.save()
            self.status.setText("已保存  /  " + name)

    def restore(self, index=None):
        name = self.preset.currentText() if index is None else self.preset.itemText(index)
        if name in self.presets:
            plan = self.presets[name]
            if isinstance(plan, list):
                plan = {"names": plan}
            self.chosen = set(plan["names"])
            self.resources = set(plan.get("resources", [])) & self.chosen
            self.threshold.setValue(plan.get("threshold", 8))
            self.conditional.setChecked(plan.get("conditional", True))
            self.balance.setText("最近资金 —")
            self.populate()
            self.status.setText("已切换  /  " + name)

    def clear(self):
        self.chosen.clear()
        self.resources.clear()
        self.populate()

    def populate(self):
        self.items.blockSignals(True)
        self.items.clear()
        kind = self.kind.currentText()
        for name, (k, g, trait) in DB.items():
            if kind not in ("全部", k) and not (kind == "已选" and name in self.chosen):
                continue
            if self.query.text().strip().lower() not in (name + g + trait).lower():
                continue
            if self.grade.currentIndex() and g != str(self.grade.currentIndex()):
                continue
            item = QListWidgetItem(name, self.items)
            item.setData(Qt.UserRole, name)
            item.setData(Qt.UserRole + 1, [k, g, trait])
            item.setToolTip(name + "   " + k + "  " + trait)
            item.setCheckState(Qt.Checked if name in self.chosen else Qt.Unchecked)
        self.items.blockSignals(False)
        self.total.setText(f"{self.items.count()} 项")
        self.empty.setVisible(not self.items.count())
        self.describe()

    def select_results(self):
        added = {
            self.items.item(i).data(Qt.UserRole) for i in range(self.items.count())
        } - self.chosen
        self.chosen.update(added)
        if self.add_group.currentIndex() == 1:
            self.resources.update(added)
        self.populate()

    def toggle(self, name):
        offset = self.items.verticalScrollBar().value()
        if name in self.chosen:
            self.chosen.remove(name)
            self.resources.discard(name)
        else:
            self.chosen.add(name)
            if self.tabs.currentIndex() == 1 and self.add_group.currentIndex() == 1:
                self.resources.add(name)
        self.populate()
        self.items.verticalScrollBar().setValue(offset)

    def switch_group(self, name):
        if name in self.chosen:
            self.resources.symmetric_difference_update([name])
            self.populate()

    def display_funds(self, value):
        message = "未识别" if value is None else str(value)
        self.balance.setText("最近资金 " + message)
        self.balance.setToolTip(
            "本轮只停资源牌"
            if value is None or value < self.threshold.value()
            else "本轮命中其他牌"
        )

    def describe(self):
        self.summary.setText(
            f"资源牌 {len(self.resources)}    其他牌 {len(self.chosen-self.resources)}"
        )
        self.selected.clear()
        for n in sorted(self.chosen, key=lambda n: (n not in self.resources, n)):
            resource = n in self.resources
            item = QListWidgetItem(("◆  " if resource else "◇  ") + n, self.selected)
            item.setData(Qt.UserRole, n)
            item.setToolTip(n + " · 点击转为" + ("其他牌" if resource else "资源牌"))
            if resource:
                item.setForeground(frontend.QColor("#ffcf69"))
        self.tip.setText(
            "点击切换分组 · 在目标库增删" if self.chosen else "在目标库中点选干员或装备"
        )
        frontend.update_matches(self, DB)

    def reset(self):
        for w, v in zip(self.fields, SAMPLE):
            w.setValue(v)
        self.preview()

    def adjust(self):
        self.stop.set()
        self.mode.setText("●  离线预览")
        self.out = []
        self.readtime.setText("待识别")
        frontend.update_matches(self, DB)
        self.win = None
        if self.image is None:
            self.strip.setText("请打开截图或进行实机预览")
            self.result.clear()
            return
        self.result.setText("布局已改变，请重新识别")
        try:
            parts = crops(self.image, self.layout_values())
            line = Image.new("RGB", (sum(p.width + 6 for p in parts), parts[0].height), "#10191f")
            x = 0
            for p in parts:
                line.paste(p, (x, 0))
                x += p.width + 6
            q = QImage(line.tobytes(), *line.size, line.width * 3, QImage.Format_RGB888).copy()
            self.strip.setPixmap(
                QPixmap.fromImage(q).scaled(264, 52, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )
        except Exception as e:
            self.strip.setText(str(e))

    def preview(self):
        self.adjust()
        if self.image is None:
            return False
        try:
            t = time.perf_counter()
            out = self.reader.read(crops(self.image, self.layout_values()))
            ms = (time.perf_counter() - t) * 1000
            self.out = out
            frontend.update_matches(self, DB)
            self.readtime.setText(f"{self.image.width} × {self.image.height}    {ms:.1f} ms")
            self.result.setText(
                f"{self.image.width} × {self.image.height}   /   {ms:.1f} ms     "
                + "    ".join((n or "?") + f" {s:.0%}" for n, s in out)
            )
            return all(n in DB and s >= 0.7 for n, s in out)
        except Exception as e:
            self.result.setText(str(e))
            return False

    def sample(self):
        self.image = game(Image.open(ROOT / "reference.jpg"))
        self.reset()
        self.status.setText("离线参考图  /  Ⅴ级六槽")

    def load(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "打开游戏截图", "", "图片 (*.png *.jpg *.jpeg *.bmp)"
        )
        if path:
            try:
                self.image = game(Image.open(path))
                self.preview()
                self.status.setText("离线图片  /  " + path)
            except Exception as e:
                self.status.setText(str(e))

    def keys(self):
        now = {k for k in (118, 119, 120) if live.down(k)}
        new = now - self.old
        self.old = now
        try:
            if 120 in now or (119 in new and self.active):
                self.stop.set()
            elif self.active:
                return
            elif 118 in new:
                self.connect_game()
            elif 119 in new:
                if not self.isActiveWindow():
                    live.foreground()
                self.start()
        except Exception as e:
            self.status.setText(str(e))

    def connect_game(self):
        if self.active:
            return
        try:
            self.adjust()
            win = live.Window()
            self.image = win.grab()
            ok = self.preview()
            self.tabs.setCurrentIndex(0)
            self.mode.setText("●  实机预览")
            self.win = win
            self.status.setText(
                "预览完成，可直接开始检索" if ok else "有未识别项，请核对布局。未命中将继续刷新"
            )
        except Exception as e:
            self.status.setText(str(e))

    def start(self):
        if self.active:
            return
        if not self.chosen:
            self.status.setText("请先在目标库选择商品")
            return
        try:
            self.win = live.Window()
            self.win.activate()
        except Exception as e:
            self.status.setText("未能切换至游戏，未发键：" + str(e))
            return
        self.last_reason = ""
        self.connect_btn.setEnabled(False)
        self.start_btn.setEnabled(False)
        self.save()
        self.stop.clear()
        self.rate_samples.clear()
        self.active = True
        params = (
            self.win,
            self.reader,
            self.layout_values(),
            set(DB),
            set(self.chosen),
            self.stop,
            self.report,
            self.delay.value(),
        )
        self.tabs.setCurrentIndex(0)
        self.mode.setText("●  检索中")
        self.status.setText("检索中")
        self.single.setEnabled(False)
        self.balance.setText("最近资金 —")
        self.threshold.setEnabled(False)
        self.conditional.setEnabled(False)
        options = dict(
            single=self.single.isChecked(),
            resources=set(self.resources),
            threshold=self.threshold.value() if self.conditional.isChecked() else None,
        )
        self.worker = threading.Thread(target=self.run, args=params, kwargs=options, daemon=True)
        self.worker.start()

    def report(self, count, out, hit, unsure):
        self.info.emit(count, out, hit, unsure, time.perf_counter())

    def display_scan(self, count, out, hit, unsure, now):
        self.out = out
        frontend.update_matches(self, DB)
        if self.rate_samples and (
            now - self.rate_samples[-1][0] > 1.5 or count <= self.rate_samples[-1][1]
        ):
            self.rate_samples.clear()
        self.rate_samples.append((now, count))
        self.rate_samples = self.rate_samples[-9:]
        t0, c0 = self.rate_samples[0]
        rate = f" · {(count-c0)/(now-t0):.1f} 次/秒" if now > t0 else ""
        self.readtime.setText(f"已刷 {count} 次" + rate)
        if hit:
            self.rate_samples.clear()
        weak = [
            f'第{i}格 {n or "空白"} {s:.0%}'
            for i, (n, s) in enumerate(out, 1)
            if n not in DB or s < 0.70
        ]
        self.last_reason = "命中 " + "、".join(sorted(hit)) if hit else ""
        self.status.setText(
            self.last_reason + "，等待手动 D"
            if hit
            else ("继续检索 · " + "、".join(weak) if unsure else "检索中")
        )
        self.mode.setText("●  已暂停" if self.last_reason else "●  检索中")
        self.result.setText("    ".join((n or "?") + f" {s:.0%}" for n, s in out))

    def show_wait(self, reason):
        self.rate_samples.clear()
        self.last_reason = reason
        self.mode.setText("●  等待 D" if reason else "●  检索中")
        self.status.setText(reason + "，按 D 继续" if reason else "已收到 D，正在检查新牌")

    def run(self, *args, single=False, **options):
        try:
            with live.ManualD(args[0]) as manual:
                live.scan_loop(
                    *args,
                    single=single,
                    pressed=manual,
                    on_wait=self.waiting.emit,
                    on_funds=self.funds_read.emit,
                    **options,
                )
            self.finish.emit("单次测试完成" if single and not self.stop.is_set() else "已停止")
        except Exception as e:
            self.finish.emit("已停止  /  " + str(e))

    def finished(self, msg):
        self.active = False
        self.mode.setText("●  已停止")
        self.connect_btn.setEnabled(True)
        self.start_btn.setEnabled(True)
        self.single.setEnabled(True)
        self.conditional.setEnabled(True)
        self.threshold.setEnabled(self.conditional.isChecked())
        self.status.setText((self.last_reason + "  /  " if self.last_reason else "") + msg)

    def closeEvent(self, event):
        self.stop.set()
        if self.active:
            event.ignore()
            QTimer.singleShot(150, self.close)
            return
        self.save()
        event.accept()


if __name__ == "__main__":
    smoke = "--self-test" in sys.argv
    if smoke:
        print("Imports OK", file=diagnostic)
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    if smoke:
        print("Qt OK", file=diagnostic)
    ui = App()
    if smoke:
        ui.timer.stop()
        result = ui.reader.read([Image.new("RGB", (160, 36)) for _ in range(6)])
        print("OCR OK", file=diagnostic)
        if len(result) != 6 or not DB or not live.Library.framework() or not live.Library.toolkit():
            sys.exit(1)
        import ctypes

        if getattr(sys, "frozen", False):
            ctypes.WinDLL(str(ROOT / "maa/bin/MaaWin32ControlUnit.dll"))
        print("MaaFramework OK", file=diagnostic)
        ui.show()
        app.processEvents()
        ui.hide()
        print("UI OK", file=diagnostic)
        del ui
        del app
        print("PASS", file=diagnostic)
        sys.exit(0)
    ui.show()
    sys.exit(app.exec_())
