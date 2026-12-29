# RT-VSP · RK3588 双板视频处理系统

**E8CK 工程审阅版　｜　KiCad 10.0.8　｜　未放行制板或贴装**

[三分钟设计视频](Media/RT-VSP-E8CK.mp4) · [中文字幕](Media/RT-VSP.zh-CN.srt) · [离线查线页](Documentation/Results.html) · [原理图与装配说明](Documentation/Review.md) · [检查复现](Documentation/Reproduce.md)

![双板装配模型，核心板位于拓展板上方](Documentation/cover.jpg)

本版将计算、内存和存储放在可插拔的上板，把电源入口、视频采集、显示输出、网络和连接器放在底板。四组 0.5 mm 间距的 100 针连接器负责板间互联。图中使用标称尺寸模型，尚未进行实物验证。

| | 核心板 C | 拓展板 B |
|---|---|---|
| 可编辑工程 | [CoreBoard](CoreBoard/RTVSP_CoreBoard.kicad_pro) | [CarrierBoard](CarrierBoard/RTVSP_CarrierBoard.kicad_pro) |
| 原理图 | [25 页 PDF](Documentation/C_schematic.pdf) | [23 页 PDF](Documentation/B_schematic.pdf) |
| 布局与布线 | [8 层 PCB](CoreBoard/RTVSP_CoreBoard.kicad_pcb) | [6 层 PCB](CarrierBoard/RTVSP_CarrierBoard.kicad_pcb) |
| 外形与候选叠层 | 65.05 × 61.90 mm，双切角，2+4+2 HDI | 98 × 98 mm，2+2+2 HDI |
| 已绘制 / 实装位 | 566 / 528 | 763 / 732 |
| 主要功能 | RK3588、2 × 4 GB LPDDR4X、32 GB eMMC、RK806-1 | 12 V 输入、HDMI 一进两出、千兆以太网、USB、TF、SATA |
| ERC / DRC / 未连接 / 图板差异 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |

## 如何查看

下载完整目录并保留相对位置，在 KiCad 中分别打开两份工程。打开 `Documentation/Results.html` 可以离线查找信号、单路供电、工艺提醒和触点。网页上看到源码时，请解压完整工程后用浏览器打开本地 HTML。视频原片、工程快照与 SHA-256 校验文件在本版本的 Releases 页面。

- [400 点装配映射](Verification/assembled400.csv)覆盖 376 个有效互联、10 个仅核心板使用的预留触点、14 个两侧空置触点。[预留触点表](Verification/reserved_10.csv)记录芯片引脚、去向和悬空依据。
- [实装 BOM](Verification/BOM/by_part.csv)包含 173 个立创编号，[逐位置表](Verification/BOM/all_sites.csv)另列 61 个不装位和 8 个铜连接。159 项历史单价的折算小计约 1,219.09 元，另 14 项无价格，未计制板与贴装。
- [联合 STEP](Documentation/Mechanical/RTVSP_E8CK_assembly.step)可用于外形审查。三维模型包括简化件。高度公差、连接器浮动和回流焊后的实物间隙仍需验证。

## 制板前优先处理

| 项目 | 当前证据 | 继续验证 |
|---|---|---|
| [供电与保护](Documentation/Power.md) | 12 V 输入若持续取 25 W，电流约 2.083 A，高于 F1 标称保持电流 2 A。GPU、LOGIC 的独立压力工况正向压降均约 61 mV。 | 按最低输入电压和最高环境温度复核保护、启动浪涌、反馈和芯片端动态电压。 |
| [高速信号](Documentation/Signals.md) | PCIe 3.0 约 81.1% 线长处于估算目标带内。USB 2.0 有较长的参考地中断，DDR 部分约束的模型余量很小。 | 用板厂确认的叠层与封装、连接器模型复算，开展通道仿真和样板实测。 |
| [加工与贴装](Documentation/Manufacturing.md) | 980 段激光微孔的名义深径比达 0.994。按 100 µm 箔厚，核心板 213 个开口的面积比低于 0.66。 | 确认二阶 HDI、孔填充与盖铜、成品环宽、阻抗和钢网方案。 |

**本地检查范围**包括全板 ERC、DRC、网表、铜连接、Gerber 与钻孔回读，以及基于几何和假设的 SI、PI、DFM 筛查。尚无嘉立创工程审核结论、上电记录、DDR 训练、眼图、热测试或样机功能报告。Manufacturing 目录仅供审阅。

## 设计来源

本项目改自 [SuperPixelElectronics 的 RK3588 双板设计](https://github.com/SuperPixelElectronics/Embedded_Core_Boards/tree/69064b647bad5d2a34caebd172718c8dbe3fe998/RK3588)。参考设计及其改作沿用 [CC BY-NC-SA 4.0](LICENSE.reference)。请一并阅读[来源、修改记录及模型许可](THIRD_PARTY_NOTICES.md)和[技术资料索引](Documentation/Sources.md)。
