# RT-VSP E8CK 的来源与修改记录

## 上游双板设计

Copyright (c) 2026 [SuperPixelElectronics](https://github.com/SuperPixelElectronics)

本工程以 [Embedded_Core_Boards 的 RK3588 子目录](https://github.com/SuperPixelElectronics/Embedded_Core_Boards/tree/69064b647bad5d2a34caebd172718c8dbe3fe998/RK3588)为上游设计，固定修订号为 `69064b647bad5d2a34caebd172718c8dbe3fe998`。原作者的[来源说明](https://github.com/SuperPixelElectronics/Embedded_Core_Boards/blob/69064b647bad5d2a34caebd172718c8dbe3fe998/RK3588/README.md)还列出野火鲁班猫及 Rockchip 设计指南等参考资料。早期 RT-VSP 评审另对照过 Orange Pi 5 Plus V1.3.1 的接口组成。

保留[原始许可文本](LICENSE.reference)、[上游许可链接](https://github.com/SuperPixelElectronics/Embedded_Core_Boards/blob/69064b647bad5d2a34caebd172718c8dbe3fe998/RK3588/LICENSE)及其免责声明。上游双板设计、RT-VSP 对该部分的改作及视频中对其展示的改作依 [CC BY-NC-SA 4.0 国际版](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-hans)分享。再分发和改作应保留适用的署名、来源、修改标识、非商业用途和相同方式共享条件。商业利用应另行核实权利。未对第三方内容或工具授予新的许可。

### 历次主要改动

- RevB 调整视频采集、电路及核心板铜图。B1、B2 重绘板框、板间连接和部分电路。
- KiCad 版本重新组织分层原理图、局部项目库、引脚映射、板对板连接、存储器、电源反馈、保护、布局和走线。当前核心板与拓展板为八层和六层 HDI 候选结构。
- E8CK 保留十个有意悬空的拓展端点说明，包含存储卡等长、USB 插向、PCIe 3.0 截面调整，以及独立的几何、供电和工艺审查。上游设计的实测情况不适用于本版。

## 模型、器件库与图纸

[KiCad 官方模型子集](Models3D/KiCad/NOTICE.md)共 18 个 STEP，逐文件与 KiCad 10 随附模型核对，保留文件头、原库目录和[许可声明](Models3D/KiCad/LICENSE.md)。该模型集合适用 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。电子设计例外和单独再分发模型集合的差别见 [KiCad 官方条款](https://www.kicad.org/libraries/license/)。

其余模型包含项目建立的简化封装和连接器外形，部分只表示空间占用。TXGA 配合件采用[参数化包络](Automation/btb_envelope.py)。项目数值焊盘数据及绘图过程见 [pad_dimensions.json](Automation/pad_dimensions.json) 和 [land_draw.py](Automation/land_draw.py)。采购型号和尺寸用于识别器件。图纸内的三维外形不代表厂商提供的装配公差保证。

软件工具、第三方厂商的手册、商标和目录仍归各自权利人。此包不附带 KiCad、商业 DFM 程序、目录缓存、厂商整册资料或厂商原始装配模型。独立复核脚本按[依赖清单](Automation/Integrity/requirements.txt)使用外部软件包，各依赖适用各自条款。任何上游作者、厂商和工具提供方均未为本版的可制造性或性能背书。
