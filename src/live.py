"""Game controls. Never send a key from offline or preview paths."""

from reader import Image, np, USER_DIR, boxes, funds_box
import ctypes as ct
import time
import threading
from maa.controller import Win32Controller
from maa.define import MaaWin32InputMethodEnum as Input, MaaWin32ScreencapMethodEnum as Capture
from maa.toolkit import Toolkit
from maa.buffer import ImageBuffer
from maa.library import Library

user = ct.WinDLL("user32")
user.GetForegroundWindow.restype = ct.c_void_p
user.SetForegroundWindow.argtypes = [ct.c_void_p]
user.IsIconic.argtypes = [ct.c_void_p]
user.GetWindowTextW.argtypes = [ct.c_void_p, ct.c_wchar_p, ct.c_int]


def down(code):
    return bool(user.GetAsyncKeyState(code) & 0x8000)


def foreground():
    hwnd = user.GetForegroundWindow()
    buf = ct.create_unicode_buffer(256)
    user.GetWindowTextW(hwnd, buf, 256)
    if not hwnd or buf.value.strip().lower() not in ("明日方舟", "arknights"):
        raise RuntimeError("请在明日方舟游戏窗口内操作，当前窗口标题未匹配")
    return hwnd


class RefreshInterrupted(RuntimeError):
    """The game can stay connected while the player refreshes manually."""


class Window:
    def __init__(self):
        Toolkit.init_option(USER_DIR / "runtime")
        matches = [
            w
            for w in Toolkit.find_desktop_windows()
            if w.window_name.strip().lower() in ("明日方舟", "arknights")
        ]
        if len(matches) != 1:
            raise RuntimeError("请仅打开一个明日方舟游戏窗口")
        handle = matches[0].hwnd
        self.hwnd = getattr(handle, "value", handle)
        if user.IsIconic(self.hwnd):
            raise RuntimeError("请先还原最小化的游戏窗口")
        self.controller = Win32Controller(
            self.hwnd, screencap_method=Capture.FramePool, keyboard_method=Input.Seize
        )
        if not self.controller.post_connection().wait().succeeded:
            raise RuntimeError("连接失败")
        if not self.controller.set_screenshot_use_raw_size(True):
            raise RuntimeError("无法启用原始分辨率")
        self.size = None

    def check(self):
        if user.GetForegroundWindow() != self.hwnd or foreground() != self.hwnd:
            raise RuntimeError("游戏已失焦，停止发送 D")

    def activate(self):
        if user.GetForegroundWindow() != self.hwnd:
            user.SetForegroundWindow(self.hwnd)
            for _ in range(15):
                if user.GetForegroundWindow() == self.hwnd:
                    break
                time.sleep(0.02)
        self.check()

    def grab(self, layout=None):
        if layout is not None:
            self.check()
        job = self.controller.post_screencap().wait()
        if not job.succeeded:
            raise RefreshInterrupted("截图失败")
        # Keep the native buffer alive until PIL has copied the six small crops.
        # job.get() deep-copies the entire 16 MB frame on every poll.
        if layout is None:
            frame = job.get()
        else:
            buf = ImageBuffer()
            api = Library.framework()
            if not api.MaaControllerCachedImage(self.controller._handle, buf._handle):
                raise RefreshInterrupted("截图缓存读取失败")
            ptr = api.MaaImageBufferGetRawData(buf._handle)
            shape = (
                api.MaaImageBufferHeight(buf._handle),
                api.MaaImageBufferWidth(buf._handle),
                api.MaaImageBufferChannels(buf._handle),
            )
            if not ptr or min(shape) <= 0 or shape[2] not in (3, 4):
                raise RuntimeError("截图格式异常")
            frame = np.ctypeslib.as_array(ct.cast(ptr, ct.POINTER(ct.c_uint8)), shape=shape)
        h, w = frame.shape[:2]
        if self.size is None:
            self.size = (w, h)
        if (w, h) != self.size:
            self.size = (w, h)
            raise RefreshInterrupted("游戏窗口尺寸已变")
        if layout is None:
            return Image.fromarray(frame[:, :, :3][:, :, ::-1])
        # Keep native memory alive until the decision for this frame is complete.
        self._snapshot = buf, frame
        return [
            Image.fromarray(frame[y:b, x:r, :3][:, :, ::-1])
            for x, y, r, b in boxes(self.size, layout)
        ]

    def funds_crop(self):
        buf, frame = self._snapshot
        x, y, r, b = funds_box(self.size)
        return Image.fromarray(frame[y:b, x:r, :3][:, :, ::-1])

    def press(self):
        self.check()
        try:
            if not self.controller.post_key_down(68).wait().succeeded:
                raise RefreshInterrupted("MaaFramework 发送 D 失败")
            time.sleep(0.026)
        finally:
            if not self.controller.post_key_up(68).wait().succeeded:
                raise RuntimeError("D 键释放失败")


class ManualD:
    """Retain a short D tap while the worker is blocked in capture or OCR."""

    def __init__(self, win):
        self.win = win
        self.closed = threading.Event()
        self.pending = threading.Event()
        self.lock = threading.Lock()
        self.worker = threading.Thread(target=self._watch, daemon=True)

    def __enter__(self):
        self.worker.start()
        return self

    def __exit__(self, *exc):
        self.closed.set()
        self.worker.join()

    def _watch(self):
        while not self.closed.is_set():
            with self.lock:
                if user.GetForegroundWindow() == self.win.hwnd and down(68):
                    self.pending.set()
            self.closed.wait(0.003)

    def __call__(self):
        return self.pending.is_set() or down(68)

    def release(self, stop):
        while not stop.is_set():
            self.win.check()
            with self.lock:
                if not down(68):
                    self.pending.clear()
                    return
            stop.wait(0.004)

    def auto(self, stop):
        # Don't turn the assistant's own simulated D into a manual resume.
        with self.lock:
            if stop.is_set() or self():
                return False
            self.win.press()
            return True


def diff(a, b):
    return np.abs(a - b).mean(axis=(1, 2))


def text_masks(regions):
    # Fixed-size masks compare the white glyphs, ignoring animated card backgrounds.
    if len(regions) != 6:
        return None
    rgb = np.stack([np.asarray(c.resize((112, 28), Image.Resampling.BILINEAR)) for c in regions])
    mask = (rgb[:, :, :, 0] > 174) & (rgb[:, :, :, 1] > 174) & (rgb[:, :, :, 2] > 174)
    density = mask[:, 5:23, :28].mean(axis=(1, 2))
    if (
        (density < 0.047).any()
        or (density > 0.55).any()
        or mask[:, :3].mean(axis=(1, 2)).max() > 0.06
    ):
        return None
    return mask


# Start sampling after the key is released, never OCR the first changed frame.
SETTLE_SECONDS = 0.25
RETRY_SECONDS = 0.50


def glyph_delta(before, after):
    delta = np.count_nonzero(before != after, axis=(1, 2))
    union = np.count_nonzero(before | after, axis=(1, 2))
    return delta / np.maximum(1, union)


def new_hand(before, after):
    return (
        before is not None and after is not None and (glyph_delta(before, after) > 0.60).sum() >= 5
    )


def ready_frame(sig, mask, last, last_mask):
    if last is None:
        return False
    if len(sig) != 6:
        return diff(last, sig).max() < 1.5
    # Even a motionless transition with four or five populated slots is incomplete.
    first = sig[:, 4:20, :20]
    if (first.std(axis=(1, 2)) < 12).any() or (first.max(axis=(1, 2)) < 165).any():
        return False
    if mask is not None and last_mask is not None:
        return glyph_delta(last_mask, mask).max() < 0.24
    # Fallback for dim/highlighted lettering: every name crop must be stable.
    return diff(last, sig).max() < 1.5 and (last[:, 4:20, :20].std(axis=(1, 2)) >= 12).all()


def wait_manual(win, pressed, stop):
    while not stop.is_set():
        win.check()
        if pressed():
            if isinstance(pressed, ManualD):
                pressed.release(stop)
            else:
                while not stop.is_set() and pressed():
                    win.check()
                    stop.wait(0.005)
            return
        stop.wait(0.005)


def filter_hits(hits, resources, threshold, read_funds, on_funds=None):
    priority = hits & resources
    if priority or not hits or threshold is None:
        return priority or hits
    try:
        value = read_funds()
    except (RuntimeError, ValueError, OSError, IndexError):
        value = None
    if on_funds:
        on_funds(value)
    return hits if value is not None and value >= threshold else set()


def scan_loop(
    win,
    reader,
    layout,
    known,
    targets,
    stop,
    report,
    delay,
    pressed=lambda: down(68),
    single=False,
    on_wait=None,
    resources=frozenset(),
    threshold=None,
    on_funds=None,
):
    count = 0
    previous = None
    prior_mask = None

    def recover(reason):
        if single:
            raise RefreshInterrupted(reason)
        win.check()
        if on_wait:
            on_wait(reason)
        wait_manual(win, pressed, stop)
        if on_wait and not stop.is_set():
            on_wait("")

    while not stop.is_set():
        last = None
        last_mask = None
        if previous is not None and stop.wait(SETTLE_SECONDS):
            return
        deadline = time.monotonic() + 1.5
        retry_at = time.monotonic() + RETRY_SECONDS - SETTLE_SECONDS
        while not stop.is_set():
            # Consume a D pressed during settling before reading its new hand.
            # Otherwise the tap would also dismiss a target on that hand.
            if not single and isinstance(pressed, ManualD) and pressed():
                pressed.release(stop)
                if stop.wait(SETTLE_SECONDS):
                    return
                last = last_mask = prior_mask = None
                previous = None
                deadline = time.monotonic() + 1.5
            grab_started = time.monotonic()
            try:
                if grab_started > deadline:
                    raise RefreshInterrupted("未确认刷新")
                regions = win.grab(layout)
            except RefreshInterrupted as exc:
                recover(str(exc))
                if stop.wait(SETTLE_SECONDS):
                    return
                last = last_mask = prior_mask = None
                previous = None
                deadline = time.monotonic() + 1.5
                continue
            sig = np.stack(
                [np.asarray(c.convert("L").resize((96, 24)), dtype=np.int16) for c in regions]
            )
            mask = text_masks(regions)
            # Allow repeated names or a dropped D after the retry interval, but
            # never bypass the per-slot readiness test, even on timeout.
            candidate = (
                previous is None or time.monotonic() >= retry_at or new_hand(prior_mask, mask)
            )
            if candidate and ready_frame(sig, mask, last, last_mask):
                break
            last, last_mask = sig, mask
            remaining = 0.008 - (time.monotonic() - grab_started)
            if remaining > 0:
                stop.wait(remaining)
        if stop.is_set():
            return
        prior_mask = mask
        out = reader.read(regions)
        ordered = tuple(n for n, _ in out)
        unsure = any(n not in known or score < 0.70 for n, score in out)
        hit = filter_hits(
            set(ordered) & targets,
            resources,
            threshold,
            lambda: reader.funds(win.funds_crop()),
            on_funds,
        )
        report(count, out, hit, unsure)
        if single and count:
            return
        if stop.is_set():
            return
        previous = sig
        if hit and single:
            raise RuntimeError("当前已命中，未发送 D")
        manual = bool(hit) or pressed()
        if not manual:
            try:
                if isinstance(pressed, ManualD):
                    manual = not pressed.auto(stop)
                else:
                    win.press()
            except RefreshInterrupted as exc:
                recover(str(exc))
                continue
            if not manual:
                count += 1
        if manual:
            if hit:
                wait_manual(win, pressed, stop)
            elif isinstance(pressed, ManualD):
                pressed.release(stop)
            else:
                while not stop.is_set() and pressed():
                    win.check()
                    stop.wait(0.005)
        stop.wait(delay / 1000)
