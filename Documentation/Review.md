# E8CK 双板电气与装配审阅

[工程首页](../README.md) · [查线页](Results.html) · [信号](Signals.md) · [电源](Power.md) · [加工](Manufacturing.md)

本版以两份 KiCad PCB、48 张原理图和相对路径引用的项目库为准。版本戳、基线哈希及放行状态见 [baseline.json](../baseline.json)。八层核心板和六层拓展板均按收费 HDI 路线评估。设计未以普通打样券为约束。

## 两板连通性

| 指标 | C | B |
|---|---:|---:|
| 有名网络 | 505 | 598 |
| 已连通的多端点网络 | 505 | 588 |
| 明示悬空的单端点网络 | 0 | 10 |
| 走线段 | 22,156 | 12,219 |
| 过孔段 | 4,424 | 1,854 |
| 原理图符号 / PCB 封装 | 566 / 566 | 763 / 763 |
| 实装 / DNP / 铜连接 | 528 / 30 / 8 | 732 / 31 / 0 |
| 缺失连接 / 无归属铜线 | 0 / 0 | 0 / 0 |

标准检查与在临时副本中启用 9 个附加规则后的检查，均未报告 ERC、DRC、未连接或图板差异。保留了基线设计规则、全板检查输出与原始电气网络。两板逐引脚分组见 [C](../Verification/C_connectivity.json) 和 [B](../Verification/B_connectivity.json)，附加规则及结果见 [AdditionalChecks](../Verification/AdditionalChecks)。

[最后 16 条核心板通路](../Verification/path_check_16.csv)直接从 PCB 复查，共追踪 725 段走线和 108 段过孔。12 段过孔只经过部分孔筒，最大剩余中心深度 0.2288 mm。C_16_baseline.json 专门保存这组通路在历史检查点的闭合依据。当前几何和哈希另由检查脚本核验。

## 10 个预留触点

拓展板在 [BTB 子页](../CarrierBoard/BTB.kicad_sch)采用局部标签与明确的无连接标记。原网名、端点和原因都能在[引脚表](../Verification/reserved_10.csv)中查到。复查脚本要求完整单端点集合与此表严格相等。

| 拓展板触点 | 连接来源与处理 |
|---|---|
| J201.95 | EXT_PWR_EN 来自 RK806 的 U1.39，核心板上已有 R26 和 U7 负载。保留原始上电采样条件。 |
| J202.92、94、96、98 | TYPEC1 的第二组 SuperSpeed 收发对。J9 为固定方向的 USB-A 主机，第二组翻转通道留空。 |
| J203.6 | TYPEC1_USB20_OTG_ID。固定主机接口无外接 ID 端。 |
| J204.47、49 | TYPEC1_SBU1、SBU2。该端口不支持 DP 辅助通道。 |
| J204.77、79 | PCIE20_0_REFCLK 差分对。当前 PIPE0 用于 J39 SATA，未接 PCIe 端点。 |

这些触点仍有核心板铜线，板端开路不代表 SoC 可任意驱动。样机阶段要核对复用、输出使能和上电默认态。将 J9 改为双向 Type-C 或将 PIPE0 改回 PCIe 都需要重新设计相关电路。

## 器件与采购

- C.U8 为 RK3588，C5156490，1088 球。C.U1 为 RK806-1，C5156483。U3、U5、U6 为 RK860 系列。
- C.U9、U10 为 CXDB5CCBM-MA-A，C38229153，200 球，目标容量合计 8 GB。封装库标识保留早期 K4F6E3S4HM 字样。采购按 MPN 和 C 编号，投产前对收料批次的球图、外壳、公差、供电和训练支持逐项签核。
- C.U11 为 KLMBG2JETD-B041，C5821038，32 GB，153 球。U12 预留的 SPI Flash 当前不装。
- C.J101–J104 采用 TXGA FBB05002-M100S1003K6MH10，C2833992。B.J201–J204 采用 FBB05002-F100S1003K6MH30，C54333813。项目自行定义焊盘与定位孔。必须核对实物 Pin 1、配对高度及四组同步插拔公差。
- B.J601 接 HDMI RX，J16、J17 接两路 HDMI TX。J7 是以太网，J8 是 USB-C。接口名称描述电路用途，对速率、协议认证、兼容显示模式和带载能力不作实测声明。

[逐位 BOM](../Verification/BOM/all_sites.csv)按板号和位号关联原理图、PCB、贴装坐标及装配状态。[汇总表](../Verification/BOM/by_part.csv)只计实装料。每个 C 编号均有对应型号来源，其中 [14 个补核型号](../Verification/BOM/catalog_14.csv)共 25 个实装位。结果确认的是目录身份、工程内属性和贴装表的一致性。电气极限、公差、替代料、库存和全部封装的原厂签核尚未完成。

[电阻复核](../Verification/BOM/resistors.md)覆盖 450 个位置，402 个实装位的阻值及标称封装相符，另 15 个不装位有备选阻值，33 个不装位未定义阻值。不得按备选料号直接贴装。历史单价来自 2026-12-12 和 2026-12-15 的目录快照，缺价项包含内存。1,000 元目标未得到支持。

## 机械检查

局部坐标以 KiCad 的 (100,55) mm 为原点，X 向右，Y 向下。核心板外框左上角为 (−1,−1.9) mm，孔位和板框共用此坐标系。[原生孔位](../Constraints/holes.csv)与[连接器坐标](../Constraints/connectors.csv)取自本版 PCB。两板分别从正面查看时，核心板触点投影到拓展板的坐标为 (79 − X, 79 − Y) mm。转换到 STEP 的 Y 向上坐标系，核心板绕 Z 转 180° 后平移 (79, −79, 5.40) mm。

[400 组触点](../Verification/assembled400.csv)和 [12 对孔位](../Verification/assembly_holes.csv)的名义中心偏移全部为零。装配模型按两相对铜面间距 3.80 mm 和板厚各 1.60 mm 建立。剔除 4 对预定配合的连接器后，检查了 387,753 对跨板包围盒，并对最近的 25 对检查实体间隔。唯一的包围盒交叠为核心板基材与 B.J38，实体间距 2.135671 mm。最近的模型间距为 B.L3 到核心板基材的 0.785 mm。

[装配回读](../Verification/step_readback.json)仅说明模型的标称关系。正式评审需叠加板弯、焊后高度、紧固件、机壳、散热器和连接器公差。文件包括[联合 STEP](Mechanical/RTVSP_E8CK_assembly.step)、[核心板 STEP](Mechanical/RTVSP_CoreBoard.step)、[拓展板 STEP](Mechanical/RTVSP_CarrierBoard.step)及 [C](Mechanical/RTVSP_CoreBoard.dxf)、[B](Mechanical/RTVSP_CarrierBoard.dxf) 两份 DXF。

## 放行顺序

1. 收齐锁定料号的封装图、RK806 批次 OTP 和电源设计依据，确认启动状态、供电保护与热余量。
2. 与加工及贴片方确认叠层、可做孔型、成品铜厚、阻抗和局部钢网。按最终参数重算高速通道、反馈和压降，变更必须重跑整套检查。
3. 样机先完成断电短路检查与受控限流上电，再验证电源时序、时钟复位、DDR 训练、存储、接口、温升及长时间组合负载。当前没有执行这些实物测试。
