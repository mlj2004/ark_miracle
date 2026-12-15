from pathlib import Path
import sys, json
from importlib.util import find_spec

FROZEN = getattr(sys, "frozen", False)
ROOT = Path(sys._MEIPASS) if FROZEN else Path(__file__).resolve().parents[1]
USER_DIR = Path(sys.executable).resolve().parent if FROZEN else ROOT
if not FROZEN and sys.prefix == sys.base_prefix and (ROOT / "packages").is_dir():
    sys.path.insert(0, str(ROOT / "packages"))
import numpy as np
from PIL import Image
import onnxruntime as ort

# Top left of first name, width, height, pitch, slot count. Units in 1/10000.
SAMPLE = (2150, 9320, 713, 289, 1138, 6)


def game(im):
    im = im.convert("RGB")
    # Only trim symmetrical black bars. Preserve real ultrawide content.
    thumb = np.asarray(im.convert("L"))
    for axis in (0, 1):
        line = thumb.max(axis=axis) > 20
        if not line.any():
            continue
        left, right = line.argmax(), line[::-1].argmax()
        if min(left, right) > 4 and abs(left - right) < 5:
            im = im.crop(
                (left, 0, im.width - right, im.height)
                if axis == 0
                else (0, left, im.width, im.height - right)
            )
    return im


def boxes(size, layout):
    x, y, w, h, p, n = layout
    if (
        min(w, h, p, n) <= 0
        or min(x, y) < 0
        or x + (n - 1) * p + w > 10000
        or y + h > 10000
        or n > 12
    ):
        raise ValueError("请检查名称框和槽数")
    a, b = size[0] / 10000, size[1] / 10000
    return [
        tuple(map(round, ((x + i * p) * a, y * b, (x + i * p + w) * a, (y + h) * b)))
        for i in range(n)
    ]


def crops(im, layout=SAMPLE):
    return [im.crop(rect) for rect in boxes(im.size, layout)]


def funds_box(size):
    w, h = size
    return round(0.930 * w), round(0.742 * h), round(0.958 * w), round(0.794 * h)


def load_aliases(catalog):
    data = json.loads((ROOT / "data/ocr_aliases.json").read_text("utf-8-sig"))
    aliases = {}
    for name, variants in data.items():
        if name not in catalog or not isinstance(variants, list):
            raise ValueError(f"请检查 ocr_aliases.json 中的名称或列表：{name}")
        for word in variants:
            if not isinstance(word, str) or not word.strip() or word in catalog or word in aliases:
                raise ValueError(f"OCR 别名为空、重复或与正式名称冲突：{word!r}")
            aliases[word] = name
    return aliases


def glyph_features(region):
    # White text on orange: the blue channel keeps contrast during highlights.
    im = region.getchannel("B").resize((132, 32), Image.Resampling.BILINEAR)
    blue = np.asarray(im, dtype=np.float32)
    if (blue[6:25, 27:44] > 155).mean() > 0.055:
        return None  # a second character
    return blue[:, :31]


def glyph_score(region, template):
    blue = glyph_features(region)
    if blue is None:
        return 0.0
    patches = np.lib.stride_tricks.sliding_window_view(blue, (26, 25))
    patches = patches - patches.mean(axis=(-2, -1), keepdims=True)
    denom = np.sqrt((patches * patches).sum(axis=(-2, -1)))
    return float(((patches * template).sum(axis=(-2, -1)) / np.maximum(denom, 1)).max())


class Reader:
    def __init__(self):
        self.catalog = set(json.loads((ROOT / "data/catalog.json").read_text("utf8")))
        self.aliases = load_aliases(self.catalog)
        glyph = np.asarray(
            json.loads((ROOT / "data/glyphs/jian.json").read_text("utf8")), dtype=np.float32
        )
        glyph = glyph - glyph.mean()
        self.jian = glyph / np.linalg.norm(glyph)
        if FROZEN:
            model = ROOT / "models/ch_PP-OCRv4_rec_infer.onnx"
        else:
            spec = find_spec("rapidocr_onnxruntime")
            if not spec or not spec.origin:
                raise RuntimeError("缺少 RapidOCR，请先运行 install.cmd")
            model = Path(spec.origin).parent / "models/ch_PP-OCRv4_rec_infer.onnx"
        if not model.is_file():
            raise RuntimeError("未找到中文识别模型，请重新运行 install.cmd")
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 4
        opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
        self.net = ort.InferenceSession(str(model), opts, providers=["CPUExecutionProvider"])
        self.key = self.net.get_inputs()[0].name
        self.labels = (
            [""] + self.net.get_modelmeta().custom_metadata_map["character"].splitlines() + [" "]
        )

    def funds(self, crop):
        # Isolate the digits from the two gold horizontal edges of the badge.
        a = np.asarray(crop)
        gold = (a[:, :, 0] > 175) & (a[:, :, 1] > 115) & (a[:, :, 2] < 150)
        density = gold.mean(1)
        rows = np.flatnonzero((density > 0.019) & (density < 0.70))
        if not rows.size:
            return None
        band = max(np.split(rows, np.where(np.diff(rows) > 1)[0] + 1), key=len)
        if not 0.23 <= len(band) / crop.height <= 0.47:
            return None
        pad = round(0.18 * len(band))
        digits = crop.crop((0, int(band[0]) - pad, crop.width, int(band[-1]) + 1 + pad))
        name, score = self.read([digits])[0]
        if not (name.isascii() and name.isdigit() and 1 <= len(name) <= 3 and score >= 0.80):
            return None
        return int(name)

    def read(self, regions):
        def trim(r):
            ink = np.flatnonzero((np.asarray(r.convert("L")) < 125).sum(0) >= 2)
            if ink.size and 0.20 < ink[-1] / r.width < 0.9:
                return r.crop((0, 0, round(ink[-1] + 0.1 * r.width), r.height))
            return r

        a = np.stack([np.asarray(trim(r).resize((192, 48))) for r in regions])
        x = np.ascontiguousarray(a[:, :, :, ::-1].transpose(0, 3, 1, 2), dtype=np.float32)
        x /= 127.5
        x -= 1
        rows = self.net.run(None, {self.key: x})[0]
        results = []
        for region, row in zip(regions, rows):
            ids = row.argmax(1)
            keep = (ids != 0) & (ids != np.r_[-1, ids[:-1]])
            name = "".join(self.labels[i] for i in ids[keep]).replace(" ", "").strip("，,·")
            score = float(row[keep].max(1).mean()) if keep.any() else 0
            name = self.aliases.get(name, name)
            if name not in self.catalog and len(name) <= 2:
                similarity = glyph_score(region, self.jian)
                if similarity >= 0.78:
                    name, score = "锏", similarity
            results.append((name, round(score, 3)))
        return results
