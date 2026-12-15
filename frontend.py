from PyQt5.QtWidgets import (
    QWidget,
    QLabel,
    QFrame,
    QGridLayout,
    QSizePolicy,
    QLineEdit,
    QListWidget,
    QComboBox,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QTabWidget,
    QSpinBox,
    QCheckBox,
    QListWidgetItem,
    QStyledItemDelegate,
    QStyle,
    QAbstractItemView,
)
from PyQt5.QtCore import Qt, QSize, QRect, QPoint
from PyQt5.QtGui import QColor, QFont, QPainter, QPolygon, QPen
from reader import SAMPLE, ROOT

STYLE = """
QWidget {color:#e8edf5; font:13px 'Microsoft YaHei UI';}
QWidget#main {background:#10151e}
QFrame#panel {background:#181f2b;border:1px solid #293343;border-radius:12px}
QLabel#title {font-size:17px;font-weight:bold}
QLabel#heading {font-size:14px;font-weight:bold}
QLabel#hint {color:#94a3bb;font-size:12px}
QLabel#gold {color:#ffce68;font-weight:bold}
QLabel#status {background:#1c2b35;color:#79e2ce;border-radius:6px;padding:8px}
QPushButton,QLineEdit,QComboBox,QSpinBox {background:#222d3d;border:1px solid #354155;
border-radius:6px;padding:4px 6px;min-height:17px}
QComboBox QLineEdit {border:none;padding:0}
QComboBox QAbstractItemView {background:#222d3d;selection-background-color:#39516a}
QPushButton:hover,QLineEdit:focus,QComboBox:focus {border-color:#ffce68}
QPushButton:pressed {background:#374052}
QPushButton#tab {border:0;background:transparent;color:#aab7cb;padding:4px 5px}
QPushButton#tab:checked,QPushButton#primary {color:#17202b;background:#ffcc64;font-weight:bold}
QPushButton#primary:hover {background:#ffde94}
QPushButton#tab:hover {color:white;background:#304056}
QPushButton#small {background:transparent;border:none;color:#ffce68;padding:2px}
QPushButton#stop {color:#ff9d93;background:#38272f;border:1px solid #603b46}
QPushButton#ocr {padding:5px 2px;font-size:12px}
QPushButton#ocr:checked {color:#ffd370;border-color:#f2b951;background:#3a3328}
QPushButton:disabled,QCheckBox:disabled {color:#8693a9}
QListWidget {background:transparent;border:0;outline:none}
QListWidget#chosen::item {padding:4px;background:#242e3e;margin-bottom:4px;border-radius:5px}
QListWidget#chosen::item:hover {background:#403039;color:#ffac9c}
QScrollBar:vertical {width:7px;background:transparent}
QScrollBar::handle:vertical {background:#405068;border-radius:3px;min-height:30px}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0px}
QTabWidget::pane {border:none}
QTabBar::tab {padding:6px 12px;color:#9daec3;border-bottom:2px solid #2a3445}
QTabBar::tab:selected {color:#ffcc64;border-bottom:2px solid #ffcc64}
"""


def label(s, kind="hint"):
    w = QLabel(s)
    w.setObjectName(kind)
    return w


def btn(s, fn, kind=""):
    w = QPushButton(s)
    w.setObjectName(kind)
    w.setCursor(Qt.PointingHandCursor)
    w.clicked.connect(fn)
    return w


def line(parent, *widgets):
    row = QHBoxLayout()
    row.setSpacing(8)
    parent.addLayout(row)
    for w in widgets:
        if w is None:
            row.addStretch()
        else:
            row.addWidget(w)
    return row


def panel(parent):
    w = QFrame()
    w.setObjectName("panel")
    parent.addWidget(w)
    layout = QVBoxLayout(w)
    layout.setContentsMargins(9, 8, 9, 8)
    layout.setSpacing(6)
    return layout


class Logo(QWidget):
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        for y, c in [(14, "#916e38"), (7, "#e4a83a"), (0, "#ffda81")]:
            p.setBrush(QColor(c))
            p.drawPolygon(
                QPolygon([QPoint(x, y + dy) for x, dy in [(1, 11), (20, 1), (39, 11), (20, 21)]])
            )


def card_font(px, bold=False):
    font = QFont("Microsoft YaHei UI")
    font.setPixelSize(px)
    font.setBold(bold)
    return font


class Cards(QStyledItemDelegate):
    def sizeHint(self, opt, index):
        return self.parent().gridSize()

    def paint(self, p, opt, index):
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        r = opt.rect.adjusted(1, 1, -7, -7)
        name = index.data(Qt.UserRole)
        kind, g, trait = index.data(Qt.UserRole + 1)
        active = index.data(Qt.CheckStateRole) == Qt.Checked
        hover = opt.state & QStyle.State_MouseOver
        color = {
            "1": "#a5b6cc",
            "2": "#8cbbef",
            "3": "#72debc",
            "4": "#bb9bfa",
            "5": "#ffbe6f",
            "6": "#ff8978",
        }.get(g, "#ffce68")
        p.setPen(QColor("#ffca60" if active else "#536682" if hover else "#303c4e"))
        p.setBrush(QColor("#383127" if active else "#273447" if hover else "#202a39"))
        p.drawRoundedRect(r, 7, 7)
        x, y = r.x() + 10, r.y() + 9
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#25" + color[1:]))
        p.drawRoundedRect(QRect(x, y, 30, 34), 5, 5)
        p.setPen(QColor(color))
        p.setFont(card_font(14, True))
        p.drawText(QRect(x, y, 30, 34), Qt.AlignCenter, dict(zip("123456", "ⅠⅡⅢⅣⅤⅥ")).get(g, "★"))
        p.setFont(card_font(14, True))
        p.setPen(QColor("#ffda82" if active else "#edf3ff"))
        p.drawText(x + 40, y + 14, p.fontMetrics().elidedText(name, Qt.ElideRight, r.width() - 83))
        p.setFont(card_font(12))
        p.setPen(QColor("#a4b3c9"))
        sub = trait or ("自选干员" if kind == "自选" else kind)
        p.drawText(x + 40, y + 33, p.fontMetrics().elidedText(sub, Qt.ElideRight, r.width() - 60))
        p.setPen(QColor("#ffca60" if active else "#7a8ba4"))
        p.setFont(QFont("Segoe UI Symbol", 12))
        p.drawText(r.right() - 23, y + 14, "✓" if active else "+")
        p.restore()

    def editorEvent(self, *args):
        return False


class Grid(QListWidget):
    def resizeEvent(self, e):
        super().resizeEvent(e)
        w = self.viewport().width()
        usable = max(1, w - 6)
        self.setGridSize(QSize(usable // max(1, usable // 157), 62))


def setup(a, cfg, db):
    a.setObjectName("main")
    a.setStyleSheet(STYLE)
    screen = a.screen().availableGeometry()
    a.setMinimumSize(318, 575)
    a.resize(354, min(715, screen.height() - 65))
    a.move(max(screen.left(), screen.right() - a.width() - 15), screen.top() + 16)
    root = QVBoxLayout(a)
    root.setContentsMargins(9, 8, 9, 8)
    root.setSpacing(6)
    logo = Logo()
    logo.setFixedSize(40, 36)
    a.mode = label("● 离线预览", "gold")
    a.pin = QCheckBox("置顶")
    a.pin.setChecked(True)
    a.setWindowFlag(Qt.WindowStaysOnTopHint, True)

    def pin(checked):
        a.setWindowFlag(Qt.WindowStaysOnTopHint, checked)
        a.show()

    a.pin.toggled.connect(pin)
    line(root, logo, label("卫戍协议", "title"), None, a.mode, a.pin)
    tabs = a.tabs = QTabWidget()
    root.addWidget(tabs, 1)
    dashboard = QWidget()
    library = QWidget()
    tuning = QWidget()
    tabs.addTab(dashboard, "检索")
    tabs.addTab(library, "目标库")
    tabs.addTab(tuning, "校准")
    right = QVBoxLayout(dashboard)
    right.setContentsMargins(2, 6, 2, 0)
    right.setSpacing(5)
    lib = QVBoxLayout(library)
    lib.setContentsMargins(0, 12, 0, 0)
    lib.setSpacing(10)
    a.kind = QComboBox(a)
    a.kind.hide()
    categories = ["全部", "干员", "自选", "装备", "已选"]
    a.kind.addItems(categories)
    buttons = []
    for i, k in enumerate(categories):
        b = btn(k, lambda _, j=i: a.kind.setCurrentIndex(j), "tab")
        b.setCheckable(True)
        buttons.append(b)

    def sync():
        for i, b in enumerate(buttons):
            b.setChecked(i == a.kind.currentIndex())

    sync()
    a.kind.currentIndexChanged.connect(sync)
    a.total = label("")
    line(lib, *buttons, None, a.total)
    a.query = QLineEdit()
    a.query.setClearButtonEnabled(True)
    a.query.setPlaceholderText("名称或盟约")
    a.grade = QComboBox()
    a.grade.addItems(["全部等阶", "Ⅰ 阶", "Ⅱ 阶", "Ⅲ 阶", "Ⅳ 阶", "Ⅴ 阶", "Ⅵ 阶"])
    line(lib, a.query, a.grade, btn("全选", a.select_results))
    a.add_group = QComboBox()
    a.add_group.addItems(["其他牌", "资源牌"])
    line(lib, label("新选目标加入"), a.add_group, None, label("◆ 资源牌优先"))
    a.items = Grid()
    a.items.setFlow(QListWidget.LeftToRight)
    a.items.setWrapping(True)
    a.items.setResizeMode(QListWidget.Adjust)
    a.items.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
    a.items.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
    a.items.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    a.items.setSelectionMode(QAbstractItemView.NoSelection)
    a.items.setMouseTracking(True)
    a.items.setItemDelegate(Cards(a.items))
    a.items.itemClicked.connect(lambda it: a.toggle(it.data(Qt.UserRole)))
    lib.addWidget(a.items, 1)
    a.empty = label("没有匹配项，请更换关键词或等阶")
    lib.addWidget(a.empty)
    for signal in [a.query.textChanged, a.kind.currentIndexChanged, a.grade.currentIndexChanged]:
        signal.connect(a.populate)
    cal = QVBoxLayout(tuning)
    cal.setContentsMargins(0, 6, 0, 0)
    cal.setSpacing(4)
    sample_btn = btn("参考图", a.sample)
    sample_btn.setVisible((ROOT / "reference.jpg").is_file())
    line(cal, label("名称框", "heading"), None, sample_btn, btn("打开截图", a.load))
    a.strip = QLabel()
    a.strip.setAlignment(Qt.AlignCenter)
    a.strip.setMinimumHeight(26)
    cal.addWidget(a.strip)
    a.result = label("")
    a.result.setWordWrap(True)
    a.result.setVisible(True)
    cal.addWidget(a.result)
    cal.addWidget(label("坐标单位为万分之一，每格只保留名称。"))
    a.fields = []
    for i, (title, v) in enumerate(
        zip(["首栏 X", "名称 Y", "宽度", "高度", "间距", "槽数"], cfg.get("layout", SAMPLE))
    ):
        if not i % 2:
            row = line(cal)
        w = QSpinBox()
        w.setRange(1 if i == 5 else 0, 12 if i == 5 else 10000)
        w.setValue(v)
        w.valueChanged.connect(a.adjust)
        row.addWidget(label(title))
        row.addWidget(w, 1)
        a.fields.append(w)
    line(cal, None, btn("重置布局", a.reset), btn("重新识别", a.preview, "primary"))
    cal.addStretch()
    line(right, label("检索方案", "heading"), None, btn("保存方案", a.save_preset, "small"))
    a.preset = QComboBox()
    a.preset.setEditable(True)
    a.preset.addItems(a.presets or ["奇迹倒转"])
    a.preset.setInsertPolicy(QComboBox.NoInsert)
    current = cfg.get("current_preset")
    if current in a.presets:
        a.preset.setCurrentText(current)
    a.preset.setToolTip("选择方案立即切换；输入新名称后点保存方案")
    a.preset.activated[int].connect(a.restore)
    right.addWidget(a.preset)
    a.conditional = QCheckBox("资金阈值")
    a.conditional.setChecked(cfg.get("conditional", True))
    a.threshold = QSpinBox()
    a.threshold.setRange(0, 999)
    a.threshold.setValue(cfg.get("threshold", 8))
    a.threshold.setEnabled(a.conditional.isChecked())
    a.conditional.toggled.connect(a.threshold.setEnabled)
    a.balance = label("最近资金 —")
    a.conditional.setToolTip("低于阈值或读不到资金只停资源牌；关闭后两组均停")
    line(right, a.conditional, a.threshold, None, a.balance)
    a.summary = label("", "gold")
    line(right, a.summary, None, btn("清空", a.clear, "small"))
    a.selected = QListWidget()
    a.selected.setFlow(QListWidget.LeftToRight)
    a.selected.setWrapping(True)
    a.selected.setResizeMode(QListWidget.Adjust)
    a.selected.setGridSize(QSize(137, 32))
    a.selected.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    a.selected.setObjectName("chosen")
    a.selected.setSelectionMode(QAbstractItemView.NoSelection)
    a.selected.itemClicked.connect(lambda it: a.switch_group(it.data(Qt.UserRole)))
    right.addWidget(a.selected, 1)
    a.tip = label("在目标库中点选干员或装备")
    right.addWidget(a.tip)
    dashboard_layout = right
    left = panel(dashboard_layout)
    a.readtime = label("")
    line(left, label("商品识别", "heading"), None, a.readtime)
    a.matches = QGridLayout()
    a.matches.setSpacing(4)
    left.addLayout(a.matches)
    a.out = []
    right = panel(dashboard_layout)
    a.delay = QSpinBox()
    a.delay.setRange(0, 800)
    a.delay.setSuffix(" ms")
    a.delay.setValue(cfg.get("delay", 0))
    line(right, label("刷新额外等待"), None, a.delay)
    a.single = QCheckBox("单次测试（最多发送一次 D）")
    a.single.setChecked(False)
    right.addWidget(a.single)
    right.addWidget(label("F8 启停 · F9 停止 · 命中后按 D 继续"))
    a.connect_btn = btn("实机预览", a.connect_game)
    a.start_btn = btn("开始检索", a.start, "primary")
    line(right, a.connect_btn, a.start_btn, btn("停止", a.stop.set, "stop"))
    a.status = label("离线模式  /  参考截图", "status")
    a.status.setWordWrap(True)
    a.status.setMinimumWidth(240)
    root.addWidget(a.status)


def update_matches(a, db):
    while a.matches.count() > len(a.out):
        a.matches.takeAt(a.matches.count() - 1).widget().deleteLater()
    for i, (n, s) in enumerate(a.out):
        if i >= a.matches.count():
            b = btn("", lambda _, idx=i: a.toggle(a.out[idx][0]), "ocr")
            b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            b.setCheckable(True)
            a.matches.addWidget(b, i // 3, i % 3)
        b = a.matches.itemAt(i).widget()
        b.setEnabled(n in db)
        b.setChecked(n in a.chosen)
        b.setText(n or "未知")
        b.setToolTip(f'{n or "未知"}  {s:.0%}')
