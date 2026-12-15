# 许可与第三方来源

[MIT](LICENSE) 适用于 Ark Miracle 贡献者有权许可的自有程序代码、脚本和测试。第三方软件、模型、游戏素材、名称与资料不因本项目采用 MIT 而改变许可。源码包不捆绑第三方运行库或模型权重，安装时由 pip 单独获取。

## 主要依赖

| 组件 | 上游许可 | 项目中的用途 |
| --- | --- | --- |
| [MaaFramework / maafw 6.0.0](https://github.com/MaaXYZ/MaaFramework) | LGPL-3.0 | Win32 截图和按键 |
| [MaaAgentBinary 1.0.1](https://github.com/MaaXYZ/MaaAgentBinary) | 包附带 AGPL-3.0，内部组件另查各自许可 | maafw 声明的依赖。本项目的 Win32 路径未主动启动移动端代理 |
| [RapidOCR 1.4.4](https://pypi.org/project/rapidocr-onnxruntime/1.4.4/) | Apache-2.0 | 提供 OCR 模型文件 |
| [PP-OCRv4 中文识别模型](https://huggingface.co/SWHL/RapidOCR/tree/main/PP-OCRv4) | 模型仓库标注 Apache-2.0 | ch_PP-OCRv4_rec_infer.onnx |
| [ONNX Runtime 1.32.0](https://github.com/microsoft/onnxruntime) | MIT | 本地模型推理 |
| [PyQt5 5.15.11](https://www.riverbankcomputing.com/software/pyqt/intro) | 当前 PyPI 版本为 GPLv3；商业许可需另行取得 | 桌面界面 |
| [Qt](https://www.qt.io/licensing/open-source-lgpl-obligations) | PyQt5 wheel 附带 LGPL 版本的 Qt，按实际模块核对 | 界面运行库 |
| [NumPy](https://github.com/numpy/numpy/blob/main/LICENSE.txt)、[Pillow](https://github.com/python-pillow/Pillow/blob/main/LICENSE) | 分别为 BSD-3-Clause、HPND，附带组件见各发行包 | 图像与数组处理 |

## 再分发

- **单独使用自有源码**：MIT 允许商用、修改和再分发。副本或实质性部分需要附上版权声明和许可声明，见 [LICENSE](LICENSE)。
- **PyQt5**：MIT 与 GPLv3 兼容，但 GPL 版 PyQt5 与应用形成的组合整体适用 [GPLv3](LICENSES/GPL-3.0-only.txt)，不能只附 MIT 即分发。分发二进制应按 GPLv3 第 6 节提供完整对应源代码，包含适用的构建脚本和依赖源代码。仅附本仓库源码不一定足够。
- **MaaFramework**：遵循 [LGPLv3 第 4 节](LICENSES/LGPL-3.0-only.txt)。分发时保留声明、附 GPL 和 LGPL 文本，允许用户用兼容修改版替换或重新链接该库，不限制为调试库修改而进行的逆向工程。分发库文件时还要履行对应源码义务。
- **MaaAgentBinary**：Python 依赖声明本身不等于本应用整体适用 AGPL。当前 Win32 代码不使用 ADB 代理，便携版构建明确排除该包。如以后分发、组合或修改该组件，请单独评估 AGPL 和内部组件条款。
- **OCR**：随包分发 Apache-2.0 模型时附许可证、保留适用的声明和 NOTICE，修改时标注变更。随包分发 ONNX Runtime 须保留 MIT 声明及适用的第三方声明。

以上为主要组件说明，并非二进制发行包的完整许可清单。打包 EXE、虚拟环境或移动端代理前，逐项核对实际随附文件、转递依赖及各自的 LICENSE、NOTICE 和源代码提供要求。

## 数据

名单与名称来源见 [README](README.md#名单来源)。catalog.json、six.json、ocr_aliases.json、glyphs/jian.json 涉及第三方资料或游戏画面衍生信息，不按 MIT 对其中的第三方权利作出授权。公开分发数据前请另行核对来源的使用及署名条件。
