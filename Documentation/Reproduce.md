# 离线检查复现

[工程首页](../README.md) · [全板核验工具](../Automation/verify_review.py) · [SI / PI / DFM 入口](../Automation/Integrity/run_review.py)

本版在 KiCad 10.0.8 和 Python 3.13 环境复查。先在完整、未经修改的发布目录执行以下命令。解压时保持目录层次，避免软件重写换行。SHA-256 清单从工程根目录起算，不包含清单本身。编辑前保留这一份快照，编辑后清单不再匹配是预期行为。

## 只核验保存的证据

在工程根目录使用 Python 运行，第一组检查仅需标准库。

```sh
python -B Automation/verify_review.py
python -B Automation/check_paths.py
python -B Automation/check_delay.py
```

第一项比对清单、PCB 哈希、XML 网络端点、孤立焊盘、触点和模型引用。第二项从原生核心板走线重新提取历史 16 条通路。第三项检查保存的传播延迟数据与板文件的一致性。Propagation 目录是这部分专项证据，完整的本版 SI 统计见 Verification/Integrity/SI。

## 用 KiCad 重跑全板检查

```sh
python -B Automation/verify_review.py --cli kicad-cli --extended
```

将 `kicad-cli` 替换为本机可执行文件的完整路径，或先将它加入可执行路径。该检查会在临时项目中重新导出网表、运行 ERC、重填铜区、运行 DRC 并比较图板差异。扩展模式启用 4 项 ERC 和 5 项 DRC 附加规则。原工程与保存的规则不被改写。运行时需要完整 KiCad 环境。

## 重新计算几何、电源与 CAM

需要两个 Python 环境。第一套为安装了[所列依赖](../Automation/Integrity/requirements.txt)的通用 Python。第二套随 KiCad 10 提供，必须可以导入 `pcbnew`。请使用项目外的空目录作为工作区。以下用 `KICAD_PYTHON` 表示能加载 pcbnew 的解释器可执行文件，使用时替换为实际路径。

```sh
python -m pip install -r Automation/Integrity/requirements.txt
python -B Automation/Integrity/run_review.py --kicad-python KICAD_PYTHON
```

默认在系统临时区新建工作目录，启动时显示具体位置。可用 `--work` 指定项目之外的空目录。依赖安装可使用预下载的 wheel，计算过程无须联网。不要启用 Python 的 -O 优化，部分几何和网表断言依赖标准解释模式。

| 阶段 | 处理过程 |
|---|---|
| take_native、pair_audit | 从当前原生板读取填铜、孔壁、焊盘和走线。核对 1,329 个位置、两面坐标、板间投影、136 个存储端点和 52 组差分触点。 |
| ci_paths、ci_fields、ci_timing | 重建 PCB 路径，计算二维截面、传播延迟和时序差。 |
| ci_return、ci_followup | 提取地参考间断、邻近地孔、实际相邻铜种类和 PCIe 复查坐标。 |
| ci_dfm、ci_camcheck、ci_paste | 比较净距、环宽、孔型、开窗、走线与钻孔导出，独立匹配所有钢网开口。 |
| pi_loads、pi_loop、pi_ac | 使用实际几何的电阻网格与简化 RLC 模型分别进行直流、板间回路和去耦敏感性计算。 |

入口会比较每一份已保存的计算结果。本次用空工作目录重跑，70 份 CSV / JSON 与工程内的同名文件逐字节一致。不同平台、浮点库、KiCad 补丁版本或几何遍历次序可能造成细微差异。有差异时逐项审查数值与坐标，不应覆盖旧结果来消除提示。建模假设与未覆盖内容见[信号](Signals.md)、[电源](Power.md)和[加工说明](Manufacturing.md)。

## 数据使用约定

- C、B 分别表示核心板和拓展板。位号以板为作用域，例如 C.L2 与 B.L2 是不同元件。
- SI 线段序号来自本次 PCB 遍历。涉及改线后重新抽取，优先使用 UUID 与坐标匹配对象。
- [离线查线页](Results.html)显示快照内几何信息，打开后可切换铜层并搜索位号或网络。按层选择只过滤走线，端点和过孔保留为定位标记。工艺视图收录 169 个小于 4 mil 的提醒点及 213 个 100 µm 钢网开口提醒。孔型和阻焊等其他项目请看完整 DFM 表。
- 它不会跟踪本地编辑。修改 PCB 后应重建全部衍生数据、CAM 和模型，重新确认引脚、约束与风险。随附的复核工具不负责自动批准设计或生成生产订单。

## 再生成两板 CAM 审阅包

```sh
python -B Automation/export_review.py --cli kicad-cli
```

工具在项目以外的临时目录内生成两套 Gerber、Excellon、分面坐标和审阅 ZIP。也可以通过 `--work` 传入空目录。比较时忽略生成时间、文件头的工具注释和绘图工程标识，不忽略铜层、钻孔和坐标内容。若有变化，以非零状态退出并列出差异文件。它不会改写项目内的审阅包，也不连接制板厂。
