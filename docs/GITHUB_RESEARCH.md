# GitHub 开源玩机工具调研

> 数据核对时间：2026-12-24；星数 / 许可 / 语言取自 GitHub API 公开元数据，会随时间变化。

## 核对过的仓库

| 仓库 | Star | 许可 | 语言 | 说明 |
| --- | --- | --- | --- | --- |
| [RikkaApps/Shizuku](https://github.com/RikkaApps/Shizuku) | 37631 | Apache-2.0 | Kotlin | Using system APIs directly with adb/root privileges from normal apps through a Java process started with app_p |
| [topjohnwu/Magisk](https://github.com/topjohnwu/Magisk) | 65041 | GPL-3.0 | Kotlin | The Magic Mask for Android |
| [tiann/KernelSU](https://github.com/tiann/KernelSU) | 22499 | GPL-3.0 | Kotlin | A Kernel based root solution for Android |
| [bmax121/APatch](https://github.com/bmax121/APatch) | 8398 | GPL-3.0 | Kotlin | The patching of Android kernel and Android system |
| [timschneeb/awesome-shizuku](https://github.com/timschneeb/awesome-shizuku) | 11384 | NOASSERTION | Python | Curated list of awesome Android apps making use of Shizuku |
| [Grarak/KernelAdiutor](https://github.com/Grarak/KernelAdiutor) | 633 | GPL-3.0 | Java | An application which manages kernel parameters |
| [SmartPack/SmartPack-Kernel-Manager](https://github.com/SmartPack/SmartPack-Kernel-Manager) | 778 | GPL-3.0 | Java | Source code of SmartPack-Kernel Manager, the Ultimate Tool to Manage your Kernel |
| [LibChecker/LibChecker](https://github.com/LibChecker/LibChecker) | 7445 | Apache-2.0 | Kotlin | An app to view libraries used in apps in your device. |
| [xingyeovo/HoshinoScene-oss](https://github.com/xingyeovo/HoshinoScene-oss) | 119 | MIT | Java | 星野Scene — 专业的安卓性能调度工具，深度适配高通骁龙与联发科天玑处理器。提供 CPU/GPU 调频、温控管理、帧率监控等核心功能，让性能尽在掌控。 |

## 补充调研（来自检索资料）

- **timschneeb/awesome-shizuku**（★11384）：Shizuku 生态精选清单，覆盖显示管理、自动化、音频、系统增强等大量开源工具，是「更多玩机工具」的主要索引来源。
- **aianime0012-coder/ShizuPulse**（GPL-3.0）：用 Shizuku 执行 `sh -c` 完成电源与性能档位管理——省电模式、固定性能模式、刷新率、动画缩放、缓存应用冻结、Game Mode 与遥测（`dumpsys thermalservice`、逐核频率）。
- **zenithblue-oss/mkm**（Minimal Kernel Manager，GPL-3.0）：Kotlin/Compose，CPU/GPU/Swap 管理与监控，同时考虑 Shizuku 非 Root 与 Root/Sui 两类权限路径。

## 已结合进本应用的能力

1. **性能配置页**：刷新率锁定 / 动画缩放 / 省电与固定性能模式 / 缓存冻结器，均经二次确认，状态只读采集。
2. **7 段独立采集**：借鉴「单段失败不影响全局」的容错思路；采集诊断页逐段显示引擎、退出码、耗时与原始输出。
3. **节点读取 / 节点探测**：任意 sysfs 白名单路径直读，配合 KGSL / devfreq / power_supply / thermal_zone 候选路径诊断。
4. **GPU 内核侧字段**：参考 KGSL sysfs 资料补充 `gpu_model`、`gpu_busy_percentage`、`clock_mhz`、
   `freq_table_mhz`、`devfreq/governor`、`temp`、`min/max_clock_mhz`。
5. **权限边界**：Shizuku 提供 ADB/Shell 级权限，可读取大多数节点与执行 dumpsys；写入 sysfs 调频节点通常仍需 Root（KernelSU / Magisk / APatch）。

## 许可说明

各项目许可不同（Apache-2.0 / GPL-3.0 / MIT / NOASSERTION 等）。本应用只借鉴功能思路与公开节点知识，
未复制这些项目的代码、签名密钥或包名；二次分发请遵守各自许可。
