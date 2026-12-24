# 星野调度 · Scene Lite 工具集

独立实现的安卓性能调度工具（包名 `com.yuanbao.scenelite`），深度适配 **高通骁龙 / 联发科天玑**，
并整合上游开源工程核心源码归档与 GitHub 开源玩机工具调研资料。

> 当前版本：**v1.7.0 (versionCode 8)** · 最低 Android 6.0 (API 23) · targetSdk 27

## 功能

- **CPU / GPU 全核频率实时**：每个 policy、cpu0~N、GPU 当前/上限/最小频率、可用档位、在线状态，
  1.5 / 2.5 / 5 秒实时刷新，快照 TXT 与 CSV 导出
- **7 段独立采集 + 采集诊断**：soc / cpu / gpu / bat / thermal / mem / sys 各自执行，
  单段失败不影响其它；逐段显示引擎、退出码、耗时、输出长度与原始输出，支持单段重跑
- **节点探测 / 节点读取**：列出本机实际暴露的 GPU 候选路径、power_supply、温度 zone，
  或输入任意 `/sys`、`/proc`、`/dev` 路径直接读值（白名单校验，纯只读）
- **性能配置**：刷新率、动画缩放、省电与固定性能模式、缓存应用冻结器（Shizuku 可执行，均需二次确认）
- **开源生态 / 上游核心**：13 个开源玩机工具资料索引，以及 4380 个上游核心文件的分组清单
- **体验设置 / 采集对比**：简洁模式、低负载模式、采样间隔、数据清理；最多 24 份快照任选两次对比指标变化
- **流畅度**：高频刷新就地更新 DOM、搜索防抖、采集并发锁、固定线程池、toast 去重、数字等宽
- **三档权限**：基础（只能看）/ Shizuku（更多权限，含性能配置与增强采集）/ Root（开放所有写入），统一门禁 + 能力矩阵 + 手动限制上限，详见 `docs/PERMISSION_TIERS.md`
- **体验设置 / 采集对比**：简洁模式、低负载模式、采样间隔、数据清理；最多 24 份快照任选两次对比指标变化
- **流畅度**：高频刷新就地更新 DOM、搜索防抖、采集并发锁、固定线程池、toast 去重、数字等宽
- **三档权限**：基础（只能看）/ Shizuku（更多权限，含性能配置与增强采集）/ Root（开放所有写入），统一门禁 + 能力矩阵 + 手动限制上限，详见 `docs/PERMISSION_TIERS.md`
- 温控管理、帧率监控、历史曲线、场景模式、权限中心、Shizuku 授权、主题与大字号等

## 目录

| 路径 | 内容 |
| --- | --- |
| `app/` | 完整可构建源码（Java + WebView 前端 + 构建脚本 + 预览自检） |
| `references/` | 上游 MIT 工程完整归档、4380 个核心文件压缩包与清单 |
| `docs/` | GitHub 调研报告、节点路径参考、三档权限说明、更新日志 |
| `release/` | 已签名 APK |
| `screenshots/` | 界面预览 |

## 构建

`app/build.py` 使用自带的 Android 构建工具链（aapt2 / ECJ / D8 / apksigner）与
本地 Shizuku API jar，执行：

```bash
cd app && python3 build.py
```

前端自检：

```bash
cd app && python3 preview_scene.py     # Chromium 无头渲染全部页面 + 路由自检
```

## 权限边界

- **Shizuku**：ADB / Shell 级权限，可读取绝大多数系统节点、执行 `dumpsys`、`settings` 等命令
- **Root（KernelSU / Magisk / APatch）**：写入 `/sys` 下调频与温控节点通常需要 Root，且重启后可能失效
- 本应用不提供 Root 方案；读不到的数值显示「—」而不是 0，从不伪造数据

## 来源与许可

- 本项目独立实现部分：MIT，见 `LICENSE`
- 上游参考：<https://github.com/xingyeovo/HoshinoScene-oss>（MIT），归档与边界见
  `references/UPSTREAM.md` 与 `NOTICE.md`
- 第三方玩机工具资料：见 `docs/GITHUB_RESEARCH.md`，各项目许可归各自作者

⚠️ 涉及系统级调度，不当使用可能导致设备过热、耗电异常甚至硬件损伤；使用前请自行评估，
产生的后果由使用者承担。
