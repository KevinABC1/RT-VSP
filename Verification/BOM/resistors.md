# 电阻全量复核

本版有 450 个 R 位号，涉及 53 个立创编号。核对 KiCad XML、项目物料属性、PCB 一二脚网名、装配状态、封装规格与独立目录阻值。详见[逐位置明细及来源](resistors_full.csv)。

* 402 个实装位的料号、阻值和标称封装一致。
* 15 个不装位写有备选阻值，备选料号和标称阻值相符，禁止据此当作实装。
* 33 个不装位未指定阻值。只核对目录编号、型号和封装，不推定该位置将来的阻值。

B 板 R149 在旧版汇总中缺目录条目。已在[立创 C25756 页面](https://www.lcsc.com/product-detail/Chip-Resistor-Surface-Mount_Uniroyal-Elec-0402WGF1502TCE_C25756.html)核实其为 0402WGF1502TCE，15 kΩ、0402。另有 [C327393](https://www.lcsc.com/product-detail/C327393.html)、[C320934](https://www.lcsc.com/product-detail/C320934.html)、[C7334227](https://www.lcsc.com/product-detail/C7334227.html) 三项采用项目保存的嘉立创 SMT 参数复核。旧物料清单的状态字段保留以便追溯。

这项核查不覆盖电路功能、温漂、功率裕量及库存。目录日期、两个 PCB 和 XML 的 SHA-256 可在[明细](resistors_full.csv)和[汇总](resistors_full.json)中复核。
