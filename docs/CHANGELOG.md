# 星野调度 · Scene Lite — 来源与授权说明

## 参考项目

功能设计参考 GitHub 开源仓库：

- 仓库：`xingyeovo/HoshinoScene-oss`（星野Scene / HoshinoScene）
- 地址：https://github.com/xingyeovo/HoshinoScene-oss
- 许可：MIT License（完整文本见同目录 `LICENSE.txt`）
- 版权：Copyright (c) 2026 星野Scene

原项目定位：专业的安卓性能调度工具，深度适配高通骁龙与联发科天玑处理器，
提供 CPU/GPU 调频、温控管理、帧率监控等核心功能。

## 本应用的性质

**本应用是独立实现的新应用，不是原项目的官方新版本，也不从该 Gradle 源码编译而来。**

- 包名：`com.yuanbao.scenelite`（原项目为 `com.omarea.vtools`）
- 未复用仓库内 `decompiled/` 下的反编译归档（apktool / jadx 还原产物）
- 未沿用 `app/keystore/` 或 `signing/` 中的公开签名密钥，使用独立签名
- 未复制原项目 Java 源码、资源、native 库或 kr-script 脚本
- 所有界面与调度逻辑按功能设计重新实现，基于本机 Root / Shizuku 执行只读或
  经二次确认的写入命令

## 为什么不是源码构建版

原仓库是完整 Android Gradle 工程，README 要求：

- JDK 17、Android SDK（compileSdk 36）、Gradle 8.13、AGP 8.13.0
- 含 native 层（BPF / prebuilt）、ViewBinding、303 个 Java 源文件与平台脚本

当前构建环境仅提供 JDK 11 与轻量 Android 编译工具链（API 30 编译期类库、
ecj、aapt2、d8、apksigner），不具备上述 SDK / Gradle / NDK 条件，因此按
功能设计独立实现，而非强行产出一份无法验证的「源码构建版」。

## v1.7.0 新增：三档权限（基础 / Shizuku / Root）

- **档位真正生效**：新增 `tier()` / `guardTier()`，把所有写入与命令执行入口接入统一门禁。
  档位按实际授权自动判定——Root 已授权 → 3 档；Shizuku 已授权 → 2 档；否则 1 档。
- **基础模式（只能看）**：仅保留只读能力（CPU/GPU/温度/内存/电池、节点探测与读取、
  采集诊断、历史曲线、报告导出）；性能配置、命令终端、sysfs 写入全部锁定。
- **Shizuku 模式（更多权限）**：解锁完整 sysfs / proc / dumpsys 读取、性能配置写入
  （刷新率 / 动画缩放 / 省电与固定性能模式 / 缓存冻结器）、命令终端、应用与温控策略，
  以及专属的「Shizuku 增强采集」（一次汇总 thermalservice / meminfo / battery / SurfaceFlinger，可复制导出）。
  **不需要 Root**。
- **Root 模式（开放所有权限）**：额外开放 CPU governor / 频率上限、GPU 与温控 sysfs 节点写入、
  性能模式与场景模式切换、以 Root 引擎执行任意命令。
- **权限档位页**：三档能力矩阵（12 项）、当前档位与判定来源、手动限制上限（Root 用户可主动降档防误写，
  本地安全开关，不改变系统权限）、逐级升级引导；权限中心的三档选择与之联动。
- **细节**：顶栏 / 概览 / 我的 / 终端 / 性能配置同步显示档位；二次确认警示按档位区分
  （系统设置写入 vs sysfs 节点写入），不再一律提示「需要 Root」；门禁弹窗说明当前档位、
  所需档位与具体升级路径。

## v1.6.0 新增：流畅度与体验优化

- **局部刷新**：高频采集 / FPS 采样不再整页重建 DOM，改为就地更新指标卡数值、进度条与脚注；
  滚动位置、输入焦点不再丢失。监控页每 2.5 秒的整页重绘已移除。
- **输入防抖**：开源生态与上游核心的搜索改为 180ms 防抖，并在渲染后恢复焦点与光标位置。
- **采集调度**：`collectAll` 增加并发锁与回调队列，多个定时器叠加时不会重复拉起 7 条 shell；
  顶栏显示「采集中…」状态；toast 相同内容 700ms 内去重。
- **Java 执行引擎**：`execAs` 改用 4 线程固定线程池，并捕获执行异常回传前端；
  单条 shell 等待上限由 15s 缩短为 8s，避免某段卡住拖慢整轮采集。
- **体验设置页**：简洁模式（关闭过渡/阴影/背景渐变）、低负载模式（监控 2.5s→5s、
  历史曲线 5s→10s）、实时频率采样间隔、运行状态统计与本机数据清理；设置持久化。
- **采集对比页**：每次采集自动记录最多 24 份快照，任选两次对比 CPU/GPU/温度/电量/内存变化，
  可导出文本；默认自动跟随最新两份。
- **节点收藏**：常用 sysfs 路径可收藏到本地，最多 24 条，一键填入读取。
- **UI 细节**：数字等宽避免跳动、长列表 content-visibility 按需渲染、数据管理按钮改 2 列、
  toast 去重、状态条与引导文案随数据局部更新、诊断页 7 段文案修正。

## v1.5.0 新增：上游源码与开源生态整合

- 完整归档上游 **xingyeovo/HoshinoScene-oss**（MIT）公开工程：仓库 `references/upstream-full.tar.gz`
  为完整源码归档（约 51 MB），`references/upstream-core.tar.gz` 为提取后的 **4380 个核心文件**（解压得到 `upstream-core/` 目录）
  （Java 源码、kr-script 平台脚本、native / BPF、工程还原工具、文档与配置），并保留上游 LICENSE。
- App 内新增「上游核心」页，按类别浏览 409 条高价值清单，可搜索、复制与导出完整清单。
- 调研并整合 GitHub 上的开源玩机工具能力与资料，新增「开源生态」页（13 个项目，含许可与 star 数）
  与「性能配置」页（刷新率 / 动画缩放 / 省电与固定性能模式 / 缓存应用冻结，均需二次确认）。
  参考：RikkaApps/Shizuku、topjohnwu/Magisk、tiann/KernelSU、bmax121/APatch、
  Grarak/KernelAdiutor、SmartPack/SmartPack-Kernel-Manager、LibChecker/LibChecker、
  timschneeb/awesome-shizuku、aianime0012-coder/ShizuPulse、zenithblue-oss/mkm。
- GPU 采集扩展 KGSL 内核侧字段（型号、负载百分比、clock_mhz、freq_table_mhz、devfreq 调速器、
  GPU 温度、min/max_clock_mhz）与 Mali 利用率；采集段由 6 段增加到 7 段，新增系统级状态段。
- 上游工程没有设置官网（GitHub homepage 为空），官方资料以仓库 README、LICENSE、docs/ 与
  Releases 为准；本仓库不复制其签名密钥、原包名或反编译产物作为应用代码。

## v1.4.0 新增

针对 KernelSU / Root 真机反馈修复 v1.3 的采集回归：

- **根因**：v1.3 把 soc / cpu / gpu / bat / thermal / mem 拼成一条约 6KB 的复合命令，
  其中 `echo "  $k=$(cat "$d/$k" ...)"` 这类**嵌套双引号**经 `su -c` 二次解析后
  会让 shell 在 GPU 段提前退出，后面的电池 / 温度 / 内存段完全没有执行。
  表现为 CPU 频率正常、GPU / 温度 / 电量显示「—」、内存显示 0 B。
- 现在改为 **6 条各自独立的短命令并发执行**，任一条失败不影响其它；全部消除嵌套引号，
  复杂判断移到前端 JS；GPU 候选路径由前端择取，平台仍按 `ro.board.platform` 判定。
- 新增「采集诊断」页：逐段显示引擎 / 退出码 / 耗时 / 输出长度 / 原始输出，
  支持单段重跑、复制与导出诊断文本。
- 新增「节点读取」页：输入任意 /sys、/proc、/dev 路径直接读值，内置常用节点；
  对路径做白名单校验，拒绝 shell 元字符，全部只读。
- 新增「历史曲线」页：CPU / GPU 频率、最高温度、电量多线趋势，支持 5 秒自动采样与 CSV 导出。
- 修复大字号 / 窄屏下顶部标题被挤成竖排（nowrap + pill 收缩 + 380px 断点）；
  内存读不到显示「—」而非 0 B；概览在缺数据时给出可点击的采集诊断引导。

真机上若 GPU 仍显示「—」，请打开「采集诊断」看 GPU 段是否 OK、各候选是否全为 NO，
再用「节点读取」手动试路径。厂商隐藏 GPU 频率节点时显示「—」是正确行为，本应用不伪造数值。

## v1.3.0 新增

针对 vivo V2324HA / mt6989（联发科天玑 9300）等机型的真机反馈重写采集层：

- **GPU 频率显示 0 / 误判为「高通 Adreno」**：旧实现只探测 KGSL 与少量 MTK 路径，
  且把命令输出里的 `===QCOM===` 字面标签用正则误判成高通平台。现在依次探测
  KGSL、`/sys/class/devfreq/{gpu,ged,mali}/*`、`/proc/gpufreq`、GED 旧接口，
  平台名称改由 `ro.board.platform` / `ro.hardware` 判定，单位自适应 Hz / kHz。
- **电池 0% / 0°C**：改为 `dumpsys battery` 与 `/sys/class/power_supply/*/`
  双通道，兼容 `level:` / `capacity` / `temp` / `voltage_now` 等多种格式与单位。
- **温度 0°C**：thermal_zone 增加路径与来源标注，纳入 power_supply 电池温度，
  过滤 0 值与异常值。
- 新增「全核频率实时」页：所有 CPU policy、cpu0~N、GPU 的当前/上限/最小频率、
  可用档位、在线状态，支持 1.5 / 2.5 / 5 秒实时刷新与快照 / CSV 导出。
- 新增「节点探测」页：列出本机实际暴露的 GPU 候选路径、power_supply、
  温度 zone、CPU 逐核节点与原始输出，可复制 / 导出诊断文本。
- 读不到的数值统一显示「—」而不是 0；概览 / 监控 / 调度 / 报告 / CSV 同步修正；
  概览新增「重新检测」与 Shizuku 状态文案修正。

真机上若 GPU 仍显示「—」，说明该内核没有向 shell 暴露可读的 GPU 频率节点
（部分厂商会隐藏或改用私有接口）。此时请用「节点探测」查看本机路径，
不要把「—」当成 0 MHz；本应用不会伪造数值。

## v1.2.0 新增

- 修复 Shizuku 申请顺序：早期实现会在检测到系统运行时权限未授予时先用
  `requestPermissions` 抢弹系统小框并直接返回，导致永远走不到
  `Shizuku.requestPermission`。现在优先调用后者，由 Shizuku 管理器弹出
  「要允许 XXX 使用 Shizuku 吗？/ 始终允许 / 拒绝」原生授权框；
  用户点「始终允许」后由 Shizuku 自动补齐运行时权限，授权结果再回传页面。
- 新增权限模式中心（零权限 / Shizuku / Root 三档）与首次启动授权向导。
- 新增 6 个功能页：系统属性浏览器、网络与连接、传感器与小工具、
  桌面快捷方式、应用速查、存储与文件；均基于已有原生只读桥接。
- 授权被拒绝、系统权限缺失、Root 管理器未放行均有明确引导；
  状态栏随主题变色，按钮文字不再折行。

关于授权弹窗：该对话框由 Shizuku 管理器绘制并显示，本应用无法自绘、
无法绕过，也不会伪装成系统弹窗。标题中的名称来自本应用自身的
`app_name`（星野调度），因此会显示「要允许星野调度使用 Shizuku 吗？」。

## v1.1.0 新增

- Shizuku 授权中心：一键申请、状态明细、授权测试、停用特权与撤销授权
- 三套主题（深空 / 浅色 / 极夜）与大字号，提升深色界面可读性
- 应用-场景绑定、电池与充电详情、CPU 负载曲线、温控策略详情、
  屏幕与显示信息、一键巡检、CSV 报告导出
- Root 授权失败时提供 KernelSU / Magisk / APatch 管理器直达引导

Shizuku 提供 ADB / Shell 级权限，能读取绝大多数 sysfs 节点与 dumpsys 数据；
写入 CPU 调频、GPU 限频、温控策略等节点通常仍需 Root，本应用的写入操作
依旧要求 Root 授权并二次确认。

## 使用风险

系统级性能调度涉及频率与温控节点写入。不当设置可能导致设备过热、耗电异常
甚至硬件损伤。本应用的写入操作全部需要 Root 权限并二次确认，重启后可能失效。
使用产生的后果由使用者自行承担。

原项目同样声明「仅供学习交流使用」，本应用沿用该免责立场。
