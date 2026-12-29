# 制造与装配检查

[工程首页](../README.md) · [核心板审阅包](../Manufacturing/CoreBoard/CoreBoard_DFM_REVIEW.zip) · [拓展板审阅包](../Manufacturing/CarrierBoard/CarrierBoard_DFM_REVIEW.zip) · [本地检查结果](../Verification/Integrity/DFM)

**仅供工程审查，禁止按当前文件直接投产。** 嘉立创 DFM 4.3.8 在本次环境中未能打开可用的审查窗口。以下为本地程序对 KiCad 几何、已填铜区、Gerber 和 Excellon 的交叉核验，未向工厂提交设计。没有厂商 DFM 报告、报价、工艺承诺或订单。

## 叠层与孔型

| 项目 | 核心板 C | 拓展板 B |
|---|---|---|
| 标称厚度 | 1.60 mm | 1.60 mm |
| 结构 | [2+4+2](../Constraints/stack8.json) | [2+2+2](../Constraints/carrier6.json) |
| L1 起逐层铜厚，µm | 35 / 18 / 35 / 35 / 35 / 35 / 18 / 35 | 35 / 35 / 18 / 18 / 35 / 35 |
| 介质厚度，µm | 76.4 / 99.4 / 446.8 / 108.8 / 446.8 / 99.4 / 76.4 | 87 / 99.4 / 1051.2 / 99.4 / 87 |
| 最细走线 / 最小异网净距，mm | 0.090 / 0.090500 | 0.100 / 0.100305 |
| 铜到外框最小净距，mm | 0.508 | 0.519 |
| 通孔过孔 / 埋孔 / 激光孔段 | 1,718 / 598 / 2,108 | 1,844 / 0 / 10 |
| 不同过孔中心 / 多段共中心 | 3,687 / 729 | 1,850 / 4 |
| 最大名义深径比，激光 / 埋孔 / 通孔 | 0.994 / 5.712 / 8.0 | 0.994 / 无 / 5.333 |
| 落入表贴焊盘的独立钻孔段 | 1,143 | 10 |
| CAM 钻孔与槽记录 | 4,432 | 2,090 |

候选介质与铜厚是计算输入。压合后的成品值、激光打孔方式、阻抗公差和补偿须由板厂确认。拓展板只在 L1–L2、L2–L3 使用激光孔。叠层对称不意味着两面都存在实际钻孔。孔对以逐层钻孔文件及 [C](../Verification/C_span.csv)、[B](../Verification/B_span.csv) 跨层表为准。

### 请板厂优先确认

1. 直径 0.100 mm 的激光微孔穿过标称 0.0994 mm 介质，按介厚与孔径相除为 0.994，距 1.0 仅余 0.6 µm 的介厚差。C 的 L2–L3 有 358 段，L6–L7 有 618 段。B 的 L2–L3 有 4 段。若实际介厚增加 5%，该简化值升至 1.044。需取得有效深度、成孔定义、填铜与叠孔可靠性承诺。
2. C 上存在共中心多段孔，最多 4 段。必须确认实际钻孔工序、激光填铜、机械孔树脂塞孔与平整盖铜，尤其 U8、U9、U10 及连接器焊盘。设计文件中的填充和盖铜标记仅是工艺意图。Gerber 和 Excellon 本身不能保证这些工艺得到执行。
3. B 有 1,175 个机械过孔的名义单边环宽为 0.055 mm，低于本项目优先采用的 0.075 mm。B 插件焊盘中有 101 个单边环宽小于 0.20 mm，其中 13 个小于 7 mil，最小约 0.154 mm。需复核成品孔、公差和外接插拔应力。详见[机械孔](../Verification/Integrity/DFM/B_hole_profile.csv)与[插件焊环](../Verification/Integrity/DFM/B_pin_annulus.csv)。
4. 按项目 HDI 筛查线，未找到低于 3 mil 的异网铜间距。另看 4 mil 提醒线，C 有 143 处焊盘对铜区、24 处焊盘对过孔，B 有 2 处焊盘对过孔。C 正面有 93 处阻焊开窗间桥宽约 0.100 mm。并不代表所有 35 µm 铜层与所有局部图形均获认可。需对照实际补偿和阻焊对位能力。详见 [C 净距](../Verification/Integrity/DFM/C_copper_screen.csv)与 [B 净距](../Verification/Integrity/DFM/B_copper_screen.csv)。

[嘉立创 HDI 公开说明](https://m.jlc.com/portal/server_guide_51763.html)和[加工能力总览](https://www.jlc.com/portal/vtechnology.html)供确认工艺范围。板厚、线距、残铜率、激光孔与埋孔、叠孔填平、阻抗及钢网的组合能力和价格须另行确认。两块板都未按免费券放行。

## 钢网复核

首次检查只匹配焊盘直接声明的锡膏层，剩下 C 正面 213 个、B 背面 8 个独立开口。第二次对所有 5,599 个正片开口直接与暴露铜焊盘求交。它们全部落到单个实装目标，涵盖 U11 的 153 个、U3/U5/U6 各 20 个和 MP1/MP2 各 4 个独立开口。未发现悬空、跨多个焊盘或落入 DNP 的开口。完整检查见 [C 开口表](../Verification/Integrity/DFM/C_paste_all.csv)与 [B 开口表](../Verification/Integrity/DFM/B_paste_all.csv)，优先于初次直接属性匹配统计。

用开口面积除以周长与箔厚的乘积，以 0.66 作为转印风险提醒，计算方法见 [TI SPRAAV2A](https://www.ti.com/lit/an/spraav2a/spraav2a.pdf)。以下计数低于该提醒线。

| 箔厚 | C | B |
|---:|---:|---:|
| 120 µm | 1,701 | 48 |
| 100 µm | 213 | 0 |
| 80 µm | 60 | 0 |

C 的 RK860 开口在 100 µm 箔厚时最小面积比约 0.513，80 µm 下仍只有约 0.641。按 0.66 倒推，最小开口所对应的局部厚度约需降至 77.7 µm 或以下。此数值仅供讨论阶梯钢网、开口形状和锡膏方案，不能直接指定整张钢网厚度。U11 部分开口与铜重合面积约为开口面积的 79.23%，应确认其焊膏外扩和实际转印。需以贴装厂工艺、SPI 及回流结果判定。

## 输出文件及核验范围

两板共 28 个 Gerber 和 11 个 Excellon 文件。CAM 回读与 PCB 对照 34,375 段走线、焊盘与过孔闪孔中心及 6,522 条钻孔和槽记录，未发现未匹配中心或线段，钻孔坐标舍入偏差不超过 0.5 µm。解析器对 11 个文件均报告绝对坐标指令 G90 位于头区之后，已保留提醒并核对解码坐标。这个结果不覆盖图形全像素异或、成品偏差、面铜补偿或蚀刻偏差。

- 两个审阅 ZIP 各自独立，勿混合钻孔层对。CAM 摘要见 [C](../Verification/Integrity/DFM/C_cam.json) 和 [B](../Verification/Integrity/DFM/B_cam.json)。
- 贴装文件按 [C 正](../Manufacturing/CoreBoard/front.csv)、[C 背](../Manufacturing/CoreBoard/back.csv)、[B 正](../Manufacturing/CarrierBoard/front.csv)、[B 背](../Manufacturing/CarrierBoard/back.csv) 分开，采用 KiCad 导出的绝对位置，单位 mm。相对于工程局部坐标，PosX 为 X + 100，PosY 为 −Y − 55。实装位、面别及角度已逐位对照。贴装厂视角、零度方向和极性需再审核。
