# 三档权限说明（v1.7.0）

档位按**实际授权状态自动判定**，也可以在「权限档位」页手动限制上限（本地安全开关，不改变系统权限）。

| 档位 | 判定 | 能力 |
| --- | --- | --- |
| 1 基础模式 | 未检测到 Shizuku / Root 授权 | 只能看：CPU/GPU/温度/内存/电池、节点探测与读取、采集诊断、历史曲线、报告导出 |
| 2 Shizuku 模式 | Shizuku 已授权且服务运行 | 基础档全部 + 完整 sysfs/proc/dumpsys 读取、性能配置写入、命令终端、应用/温控策略、Shizuku 增强采集 |
| 3 Root 模式 | Root（KernelSU / Magisk / APatch）已授权 | 前两档全部 + CPU governor/频率上限、GPU/温控 sysfs 写入、性能模式与场景切换、Root 引擎执行 |

## 能力矩阵（12 项）

| 能力 | 所需档位 |
| --- | --- |
| 查看 CPU/GPU/温度/内存/电池、节点探测/读取/诊断、历史曲线/对比/报告导出 | 1 |
| 完整读取 sysfs/proc/dumpsys、性能配置、命令终端、增强采集、应用/网络/温控策略 | 2 |
| CPU governor/频率上限写入、GPU/温控节点写入、性能/场景模式切换、Root 引擎命令 | 3 |

## 实现边界

- `tierReal()` 由 `rootOK()` / `shizukuOK()` 判定；`tierCap()` 是手动上限；`tier()` 取两者较小值。
- 所有写入与命令执行入口统一经过 `guardTier(min, what, desc)`：不满足时弹窗说明当前档位、所需档位与升级路径，不会静默失败。
- 二次确认文案按档位区分：`settings put` / `cmd power` 属系统设置写入（Shizuku 可执行）；
  `echo > /sys/...` 属 sysfs 节点写入（需 Root）。
- 档位只控制本应用的功能解锁，**不会提升或改变系统权限**；Shizuku 是 ADB / Shell 级权限，
  写入 sysfs 调频节点通常仍需 Root。
- 读不到的数值显示「—」而不是 0；预览截图来自模拟桩，真机表现以实际授权与节点暴露情况为准。
