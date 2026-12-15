# Ark Miracle · 卫戍协议检索助手

面向《明日方舟》官方 Windows 客户端的非官方桌面工具。为满级调度中心六槽布局设计，使用 MaaFramework 截图和发送 D，通过本地 OCR 识别干员与装备。命中目标后暂停，由玩家自行决定是否购买。工具不会购买、部署或结束回合。

**[下载 Windows x64 便携版](https://github.com/mlj2004/ark_miracle/releases/latest/download/ArkMiracle-Windows-x64.zip)**　·　[版本说明与校验值](https://github.com/mlj2004/ark_miracle/releases/latest)

1. 下载 `ArkMiracle-Windows-x64.zip`，完整解压到可写文件夹。不要直接在压缩包里运行。
2. 双击 `ArkMiracle.exe` 即可启动。无需安装 Python，保留同级 `_internal` 目录。
3. 在「目标库」选牌，打开游戏窗口，按 F7 预览、F8 启停、F9 停止。首次建议勾选「单次测试」。

> **只在可免费刷新的局面使用。** 工具不检查免费次数、回合或弹窗。OCR 漏检时可能刷过目标，免费次数耗尽时可能消耗游戏资金。自动化可能违反游戏规则并带来账号风险。

## 从源码运行

1. 准备 Windows 10/11 x64 和 [Python 3.12 x64](https://www.python.org/downloads/windows/)，安装时启用 Python Launcher 或加入 PATH。
2. 解压完整源码到可写目录。双击 `install.cmd`，首次联网下载依赖、创建项目专用的 `.venv`。模型随 RapidOCR 包安装，运行时无需联网。
3. 双击 `start.cmd`。打开「目标库」选牌，在「检索」页核对分组。建议首次先预览，再使用「单次测试」。
4. 若 Windows 拒绝发送按键，检查助手与游戏是否以相同权限运行。建议优先使用普通权限。

也可以在项目根目录运行：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -X utf8 src/app.py
```

## 构建 Windows 便携版

拿到已构建的便携版后，请完整解压到可写目录，双击 `ArkMiracle.exe`，无需安装 Python。需要新版 [Microsoft Visual C++ v14 x64 运行库](https://learn.microsoft.com/zh-cn/cpp/windows/latest-supported-vc-redist?view=msvc-170)，缺失或版本过旧时请安装或更新。保留同级 `_internal` 文件夹。退出程序后，可将原来的 `settings.json` 放在 exe 同级目录以迁移方案。

构建使用 CPython 3.12.10 x64。请使用独立虚拟环境，若打包时加载 ONNX Runtime 崩溃，请确认已更新系统 VC++ 运行库，并检查构建环境的 Python 和 Qt 目录是否带有较旧的同名运行库。

自行构建请先完成上面的环境安装，在 Windows x64 上执行：

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3
.\.venv\Scripts\python.exe tools/build_windows.py
```

构建脚本自动运行离屏自检，成功后在 `outputs/win-时间戳/` 生成 `ArkMiracle/` 和 `ArkMiracle-Windows-x64.zip`。构建产物包含自有源码，不包含本地方案。可运行 `ArkMiracle.exe --self-test` 进行离屏启动和模型测试。组合程序按 GPLv3 分发，源码位置、第三方许可与重建说明见 [THIRD_PARTY.md](THIRD_PARTY.md)。

## 界面与操作

![助手界面，使用示例目标和模拟识别结果](docs/preview.png)

| 操作 | 效果 |
| --- | --- |
| F7 / 实机预览 | 只截取并识别游戏窗口，不发送 D |
| F8 / 开始检索 | 检查当前商品，未命中自动刷新。再按 F8 停止 |
| D | 暂停时手动刷新并接续检索 |
| F9 | 停止检索 |

配置与预设保存在本机 `settings.json`，MaaFramework 日志位于 `runtime/`，两者均不进入发布包。公开反馈问题时请勿附带未经检查的日志和账号截图。

## 资金条件与分组

- 在目标库按名称、等阶或盟约筛选，指定新选目标加入哪一组。在检索页点击已选项切换分组，金色 ◆ 表示资源牌，◇ 表示其他牌。旧名单默认放在其他牌，需手动标记资源牌。保存方案会保存分组、阈值和开关。下拉选中即切换，请先保存当前修改。
- 资源牌直接暂停。只有命中其他牌且没有资源牌时，才读取这一帧右侧资金。达到阈值（默认 8）才暂停，读数失败继续刷，不使用上次读数。「最近资金」仅供参考。
- 取消勾选资金阈值后，任意已选牌均暂停，不读资金。没有选资源牌时，低资金或读数失败会一直刷新。开始检索时采用当时配置。

## PC 窗口实机操作

1. 游戏保持窗口模式且不最小化。在「目标库」选择目标。F7 或「实机预览」只用于核对布局，可跳过。
2. 在游戏或助手前台按一次 F8，或点「开始检索」。默认连续检索。需要限定最多一次自动刷新时才勾选「单次测试」。
3. 启动时会尝试切换到游戏，切出游戏即停止。F8 再按一次或 F9 停止。
4. 每轮只做一次批量 OCR，命中符合资金条件的目标即暂停。未知名称或低分未命中会继续刷新，可能错过目标牌。暂停时在游戏手动按 D，识别新一轮后接续。按 D 后游戏没刷新时可再按 D，无需重启。
5. 只在确认能免费刷新时启动，资金只用于筛选目标，不检测刷新费用或回合。自动化存在账号风险。

每次刷新松键后等待至少 250 毫秒，再连续两帧检查六格商品名称是否稳定。额外等待值在此基础上叠加。连续检索时，商品同名不会停止。画面完全不变时，约 0.5 秒后重新检查稳定的商品栏，未命中则再按 D。单次测试不会补按。画面持续不完整、截图暂时失败或发送 D 失败时，连续模式显示「等待 D」。保持游戏在前台，手动按 D 后会先检查新牌再继续，无需 F8。游戏失焦会结束检索，切回后按 F8 重启。等待时也可以按 F9 停止。

## 窗口与校准

游戏使用窗口模式，刷新快捷键设为 D。进入「校准」可以打开本地游戏截图。裁掉标题栏和桌面，确保每个框只包含完整名称。X、Y、宽高和间距以画面宽高的万分之一为单位。可选的本地 `reference.jpg` 仅供开发测试，未附在仓库中。

## OCR 错字表

编辑 data/ocr_aliases.json，按「正式名称 → 常见误读列表」维护，保存后重启。只匹配完整名称，不会全局替换同音字。不要添加空字符串、重复别名或其他真实商品名称。没有识别到文字或读出未知短词时，使用 data/glyphs/jian.json 的字形相似度辅助判断锏，不重复调用 OCR。此时显示的分数为字形相似度。

## 开发与测试

- `src/app.py`、`src/frontend.py`：窗口、方案与控制逻辑。
- `src/live.py`：MaaFramework 窗口控制、刷新状态与资金筛选。使用 MaaFramework 6.0.0 的图像缓冲接口，升级时请复测。
- `src/reader.py`：ONNX 批量 OCR、别名和单字匹配。
- `tests/check.py`：离屏 Qt、模型推理、资金阈值与模拟按键回归，不操作游戏。部分基于私人截图的额外测试在没有样本时跳过。
- `tools/release.py`：按文件白名单生成 `outputs/ark_miracle-source.zip`，不打包环境、原始截图、日志和个人配置。

```powershell
.\.venv\Scripts\python.exe -X utf8 tests/check.py
.\.venv\Scripts\python.exe tools/release.py
```

## 名单来源

tools/catalog_build.py 使用本地快照生成 data/catalog.json。PRTS 的[干员数据库](https://prts.wiki/w/卫戍协议·规程/PRTS盟约记录/干员数据库)、[装备数据库](https://prts.wiki/w/卫戍协议·规程/PRTS盟约记录/装备数据库)和 [ArknightsGameData](https://github.com/Kengxxiao/ArknightsGameData) 的六星名称。名单是静态快照，原型共用名称时仅记录首次出现的等阶和盟约。


更新名单时另行安装 `beautifulsoup4`，将上述两张 PRTS 数据表的网页快照保存为根目录下的 `干员.html` 和 `装备.html`，更新 `data/six.json` 后运行 `python tools/catalog_build.py`。日常使用无需这些快照。

## 许可

**许可范围**　项目自有源代码采用 [MIT](LICENSE)，允许商用、修改和再分发，分发副本或实质性部分须保留版权及许可声明。第三方组件、模型和数据不在此授权范围内。当前使用 GPLv3 版 PyQt5，分发与之组合的完整程序时须遵守 GPLv3。详见[第三方许可说明](THIRD_PARTY.md)。

## 项目说明

本项目与鹰角网络、PRTS 和 Maa 团队无隶属关系。游戏及第三方数据归各自权利人所有。感谢 [MaaFramework](https://github.com/MaaXYZ/MaaFramework)、[RapidOCR](https://github.com/RapidAI/RapidOCR)、[ONNX Runtime](https://github.com/microsoft/onnxruntime) 和 [PyQt5](https://www.riverbankcomputing.com/software/pyqt/)。
