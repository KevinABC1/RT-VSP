# 技术资料索引

[工程首页](../README.md) · [改动与署名](../THIRD_PARTY_NOTICES.md) · [逐料号来源](../Verification/BOM/by_part.csv)

## 电气设计依据

| 资料 | 用途 |
|---|---|
| [RK3588 Datasheet V1.9](https://files.seeedstudio.com/wiki/reComputer_RK/Documents/recomputer_rk3588/Rockchip-RK3588-Datasheet-V1.9-20241212.pdf) | 芯片功能、封装与电气边界 |
| RK3588 Hardware Design Guide，中文版 V1.3，2023-02-13 | 供电分配、接口拓扑和长度建议。第 69 页用于 BUCK1 选型，第 198 页一带用于电源压力工况，第 235 页表 3-20 用于 PCIe 3.0。 |
| RK3588 AIoT REF SCH V1.4，2023-02-13 | 核心供电、时钟、存储和外围接口对照 |
| RK3588 PinOut V1.1，2022-09-22 及 Methods for Processing Unused Pins V1.1，2022-09-15 | 球号及未用信号处理。具体条目见[预留表](../Verification/reserved_10.csv)。 |
| [RK806-1 目录条目](https://www.lcsc.com/product-detail/C5156483.html)及 RK806 Datasheet V1.3 | 上电角色、反馈及各路负载。确切 OTP 版本须与实物批次核实。 |
| [CXDB5CCBM-MA-A](https://www.lcsc.com/product-detail/C38229153.html)及[封装资料](https://atta.szlcsc.com/upload/public/pdf/source/20251128/2A0FA1E64CE1EFDC7BC81ECF2706B35F.pdf) | 双片 LPDDR4X 的型号及球图对照 |
| [KLMBG2JETD-B041](https://www.lcsc.com/product-detail/C5821038.html) | eMMC 容量和封装识别 |
| [TXGA 母座](https://m.txga.com/m18product/FBB05002-F100S1003K6MH30.html)、[C2833992](https://www.lcsc.com/product-detail/C2833992.html)、[C54333813](https://www.lcsc.com/product-detail/C54333813.html) | 连接器型号、额定电流与接触电阻 |

[补核的 14 个型号](../Verification/BOM/catalog_14.csv)区分目录核查与价格时间。[逐位置电阻表](../Verification/BOM/resistors_full.csv)保留阻值、封装、两端网名与来源。目录页面会变化，收料前须核实完整 MPN 后缀和原厂有效版本。

## 工艺与装配

- 嘉立创的 [HDI 盲埋孔板工艺参数](https://m.jlc.com/portal/server_guide_51763.html)及[工艺能力总览](https://www.jlc.com/portal/vtechnology.html)用于确定候选叠层、孔型及加工边界。最终以具体板厂书面工程确认的参数为准。
- [TI SPRAAV2A](https://www.ti.com/lit/an/spraav2a/spraav2a.pdf)第 7 页提供钢网开口面积比与转印的关系。0.66 在本项目用作复查提醒值。
- [F1](https://item.szlcsc.com/21524.html)、[C.L2](https://jlcpcb.com/partdetail/ZE-ZEPIM201610SR22M/C48945463)、[C.L14](https://jlcpcb.com/partdetail/C882599)的目录额定值与设计电流边界列入[供电审查](Power.md)。替代料还需核对热特性、封装和电感随偏置电流的变化。
