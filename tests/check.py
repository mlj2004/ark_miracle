"""No desktop capture, keyboard listening or key dispatch."""

import os, sys, threading, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from app import App, QApplication, DB
from reader import ROOT, Image, game, crops, SAMPLE, np
from live import scan_loop

a = QApplication([])
ui = App()
ui.timer.stop()
assert ui.items.count() == len(DB)
r = ui.reader
from reader import glyph_score

assert r.aliases["铜"] == "锏" and not r.catalog.intersection(r.aliases)
# A checkout without private images must still exercise the real ONNX model.
assert len(r.read([Image.new("RGB", (160, 36)) for _ in range(6)])) == 6
assert r.jian.shape == (26, 25)
src = None
if (ROOT / "reference.jpg").is_file() and (ROOT / "glyphs/jian_light.png").is_file():
    for sample in ("jian", "jian_light"):
        with Image.open(ROOT / f"glyphs/{sample}.png") as c:
            variants = [
                c.resize((round(c.width * h / 1796), round(c.height * h / 1796)))
                for h in (720, 900, 1080, 1440, 1796, 2160)
            ]
        assert all(glyph_score(v, r.jian) >= 0.78 for v in variants)
        assert all(n == "锏" for n, _ in r.read(variants))
    assert glyph_score(Image.new("RGB", (220, 52), "orange"), r.jian) < 0.78
    print("PASS: 锏 glyph and alias, 12 scaled crops")
    src = game(Image.open(ROOT / "reference.jpg"))
    expected = ["拟态物质", "星极", "焰尾", "承曦格雷伊", "华法琳", "黍"]
    assert set(expected) <= set(DB)
    for h in (720, 900, 1080, 1280, 1440, 2160):
        im = src.resize((round(h * 16 / 9), h))
        out = r.read(crops(im))
        print(im.size, out)
        assert [n for n, s in out] == expected
    times = []
    for _ in range(30):
        t = time.perf_counter()
        r.read(crops(src))
        times.append((time.perf_counter() - t) * 1000)
    print("median/p95 ms", np.percentile(times, [50, 95]))
for n in (1, 4):
    fixture = ROOT / "outputs" / f"live{n}.jpg"
    if fixture.exists():
        # Only this pair of Windows captures includes this exact title bar.
        im = Image.open(fixture).crop((1, 29, 2061, 1225))
        result = r.read(crops(im))
        assert all(glyph_score(c, r.jian) < 0.78 for c in crops(im))
        print("PC", n, result)
        assert [s for s, _ in result] == [
            "乌萨斯呼吸器",
            "Miss.Christine",
            "斥罪",
            "史尔特尔",
            "山",
            "浊心斯卡蒂",
        ]
        assert all(s in DB for s, p in result)


class Fake:
    def __init__(self):
        self.page = 0
        self.clicks = 0

    def grab(self, layout):
        return [Image.new("RGB", (96, 24), (self.page * 50,) * 3)]

    def press(self):
        self.page += 1
        self.clicks += 1

    def check(self):
        pass

    def read(self, regions):
        return [[("焰尾", 1)], [("黍", 1)], [("拟态物质", 1)], [("?", 0)]][self.page]


win = Fake()
stop = threading.Event()
state = []


def report(count, out, hit, unsure):
    state.append((count, hit, unsure))
    if len(state) == 4:
        stop.set()


edges = iter([False, False, True, False, False, True, False, False])


def manual():
    d = next(edges)
    if d:
        win.page += 1
    return d


scan_loop(win, win, SAMPLE, DB, {"黍", "拟态物质"}, stop, report, 0, manual)
assert win.clicks == 1 and state == [
    (0, set(), False),
    (1, {"黍"}, False),
    (1, {"拟态物质"}, False),
    (1, set(), True),
], state
for static in (False, True):
    win = Fake()
    if static:
        win.grab = lambda layout: [Image.new("RGB", (96, 24))]
    win.read = lambda regions: [("焰尾" if win.clicks < 2 else "黍", 1)]
    stop = threading.Event()
    retry_state = []

    def retried(count, out, hit, unsure):
        retry_state.append((count, hit))
        if hit or count >= 2:
            stop.set()

    scan_loop(win, win, SAMPLE, DB, {"黍"}, stop, retried, 0, lambda: False)
    assert win.clicks == 2 and retry_state == [(0, set()), (1, set()), (2, {"黍"})]
win = Fake()
scan_loop(
    win, win, SAMPLE, DB, {"山"}, threading.Event(), lambda *a: None, 0, lambda: False, single=True
)
assert win.clicks == 1
win = Fake()
win.read = lambda regions: [("焰尾", 1)]
win.grab = lambda layout: [Image.new("RGB", (96, 24))]
scan_loop(
    win, win, SAMPLE, DB, {"山"}, threading.Event(), lambda *a: None, 0, lambda: False, single=True
)
assert win.clicks == 1
print(
    "PASS: Qt, catalog, OCR, resume, repeated match, unknown, stalled frame, single, unchanged names"
)

win = Fake()
reads = []


def once(regions):
    reads.append(win.page)
    return [[("?", 0)], [("焰尾", 0.32)], [("黍", 0.35)]][win.page]


win.read = once
stop = threading.Event()


def watch(count, out, hit, unsure):
    if hit:
        stop.set()


scan_loop(win, win, SAMPLE, DB, {"黍"}, stop, watch, 0, lambda: False)
assert win.clicks == 2 and reads == [0, 1, 2]
print("PASS: one OCR per page, skip unknown and low score, stop on exact target")
from unittest.mock import patch
import live

# A short tap during OCR, held D at the pause boundary and a tap during a miss.
for held, first in [(False, "黍"), (True, "黍"), (False, "焰尾")]:
    win = Fake()
    win.hwnd = 11
    stop = threading.Event()
    key = threading.Event()
    seen = []
    with patch.object(live.user, "GetForegroundWindow", return_value=11), patch.object(
        live, "down", side_effect=lambda code: key.is_set()
    ):
        with live.ManualD(win) as manual:

            def read(regions):
                if win.page == 0:
                    key.set()
                    assert manual.pending.wait(0.5)
                    win.page = 1
                    if held:
                        threading.Timer(0.05, key.clear).start()
                    else:
                        key.clear()
                    return [(first, 1)]
                return [("拟态物质", 1)]

            win.read = read

            def observe(count, out, hit, unsure):
                seen.append(out[0][0])
                if len(seen) == 2:
                    stop.set()

            scan_loop(win, win, SAMPLE, DB, {"黍", "拟态物质"}, stop, observe, 0, manual)
            assert seen == [first, "拟态物质"] and not win.clicks and not key.is_set()
with patch("live.Window") as factory, patch.object(ui, "save"), patch("live.scan_loop") as loop:
    ui.chosen = {"黍"}
    assert not ui.single.isChecked()
    with patch.object(ui, "isActiveWindow", return_value=True), patch(
        "live.down", side_effect=lambda code: code == 119
    ):
        ui.keys()
        ui.worker.join()
        a.processEvents()
    factory.return_value.activate.assert_called_once()
    loop.assert_called_once()
    assert not ui.active
print("PASS: tap during OCR, held D, manual refresh on miss, one-key F8 without preview")

from live import text_masks, new_hand, Window
from unittest.mock import MagicMock

fixtures = [ROOT / "outputs" / f"live{i}.jpg" for i in (1, 4, 7)]
if all(f.exists() for f in fixtures):
    frames = [crops(Image.open(f).crop((1, 29, 2061, 1225))) for f in fixtures]
    m0, m1, m2 = map(text_masks, frames)
    assert not new_hand(m0, m1) and new_hand(m0, m2)
    assert not new_hand(m0, text_masks([Image.new("RGB", (80, 28))] * 6))
    mixed = frames[2][:3] + frames[0][3:]
    blank = Image.new("RGB", frames[0][0].size)
    partial = frames[2][:5] + [blank]
    assert not new_hand(m0, text_masks(mixed))
    win = Fake()
    sequence = [
        frames[0],
        frames[0],
        frames[1],
        mixed,
        mixed,
        partial,
        partial,
        frames[2],
        frames[2],
    ]
    win.grab = MagicMock(side_effect=sequence)
    start = time.monotonic()
    results = []
    scan_loop(
        win,
        r,
        SAMPLE,
        DB,
        {"罗比菈塔"},
        threading.Event(),
        lambda count, out, hit, weak: results.append(hit),
        0,
        lambda: False,
        single=True,
    )
    assert time.monotonic() - start >= live.SETTLE_SECONDS
    assert (
        win.grab.call_count == len(sequence)
        and win.clicks == 1
        and results == [set(), {"罗比菈塔"}]
    )
    print("PASS: reject hover, mixed and partial frames; OCR only stable full hand")
mock = MagicMock()
mock.controller.post_key_down.return_value.wait.return_value.succeeded = False
try:
    Window.press(mock)
    raise AssertionError()
except RuntimeError:
    mock.controller.post_key_up.assert_called_once_with(68)


# Recovery must preserve the worker, stop on focus loss, and never double-send.
class Stalled(Fake):
    def grab(self, layout):
        if self.page == 1:
            return [Image.new("RGB", (96, 24)) for _ in range(6)]
        return super().grab(layout)


for mode in ("resume", "target", "focus", "stop"):
    win = Stalled()
    stop = threading.Event()
    states = []
    taps = iter([True, False])

    def on_wait(reason):
        states.append(reason)
        if reason and mode == "focus":
            win.check = MagicMock(side_effect=RuntimeError("游戏已失焦"))
        if reason and mode == "stop":
            stop.set()

    def tap():
        if not states:
            return False
        if next(taps, False):
            win.page = 2
            return True
        return False

    def record(count, out, hit, unsure):
        if hit or count == 2:
            stop.set()

    try:
        with patch("live.SETTLE_SECONDS", 0), patch("live.RETRY_SECONDS", 0):
            scan_loop(
                win,
                win,
                SAMPLE,
                DB,
                {"拟态物质"} if mode == "target" else {"山"},
                stop,
                record,
                0,
                tap,
                on_wait=on_wait,
            )
        assert mode != "focus"
    except RuntimeError as e:
        assert mode == "focus" and "失焦" in str(e)
    assert win.clicks == (2 if mode == "resume" else 1)
    assert states == (["未确认刷新", ""] if mode in ("resume", "target") else ["未确认刷新"])
print("PASS: stalled refresh -> manual D -> resume/target, focus loss, F9")

from reader import funds_box
from live import filter_hits
from tempfile import TemporaryDirectory
from pathlib import Path
import app

if src is not None:
    assert r.funds(src.crop(funds_box(src.size))) == 7
assert r.funds(Image.new("RGB", (60, 64))) is None
if fixtures[0].exists():
    im = Image.open(fixtures[0]).crop((1, 29, 2061, 1225))
    assert r.funds(im.crop(funds_box(im.size))) == 14
res = {"仇白"}
other = {"锏"}
for hits, threshold, value, expected, calls in [
    (set(), 8, 9, set(), 0),
    (res, 8, 1, res, 0),
    (other | res, 8, 9, res, 0),
    (other, 8, 7, set(), 1),
    (other, 8, 8, other, 1),
    (other, 8, 9, other, 1),
    (other, 8, None, set(), 1),
    (other, 12, 11, set(), 1),
    (other, None, None, other, 0),
]:
    read = MagicMock(return_value=value)
    assert filter_hits(hits, res, threshold, read) == expected and read.call_count == calls
assert not filter_hits(other, res, 8, MagicMock(side_effect=RuntimeError("OCR")))
win = Fake()
win.funds_crop = MagicMock(return_value=Image.new("RGB", (60, 64)))
win.funds = MagicMock(side_effect=[7, 8])
win.read = lambda regions: [("锏", 1)]
stop = threading.Event()


def found(count, out, hit, unsure):
    if hit or count > 1:
        stop.set()


scan_loop(
    win, win, SAMPLE, DB, res | other, stop, found, 0, lambda: False, resources=res, threshold=8
)
assert win.clicks == 1 and win.funds.call_count == 2
with TemporaryDirectory() as folder, patch.object(app, "CONFIG", Path(folder) / "settings.json"):
    ui.presets = {"旧名单": ["仇白", "锏"]}
    ui.preset.setEditText("旧名单")
    ui.restore()
    assert ui.threshold.value() == 8 and ui.resources == set() and ui.chosen == res | other
    ui.switch_group("仇白")
    ui.threshold.setValue(12)
    ui.save_preset()
    ui.clear()
    ui.restore()
    assert ui.resources == res and ui.threshold.value() == 12
    ui2 = App()
    ui2.timer.stop()
    assert ui2.chosen == res | other and ui2.resources == res and ui2.threshold.value() == 12
print("PASS: funds boundary 7/8/9, no unnecessary OCR, fallback A, groups and legacy presets")
