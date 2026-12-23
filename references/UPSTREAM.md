# 上游源码归档说明

- 来源仓库：<https://github.com/xingyeovo/HoshinoScene-oss>（`main` 分支）
- 许可：**MIT License**，版权归上游作者所有；许可证原文见
  解压后的 `references/upstream-core/LICENSE` 与本目录的 `references/UPSTREAM-LICENSE`。
- `upstream-full.tar.gz`：上游公开工程完整源码归档（约 51 MB），含 5113 个成员。
- `upstream-core.tar.gz`：从完整归档提取的 **4380 个核心文件**，过滤掉二进制、签名密钥、
  反编译 7z 归档、超大资源与自动生成的图片；解压后得到 `upstream-core/` 目录，
  完整清单见 `core-file-list.txt`。
  ```bash
  tar -xzf references/upstream-core.tar.gz -C references/
  ```

## 分组（按 `core-file-list.txt` 统计）

| 类别 | 文件数 |
| --- | --- |
| Java 源码（jadx 还原） | 2870 |
| Android 资源 | 1125 |
| kr-script 平台脚本 | 173 |
| 工程还原工具 | 87 |
| Native / BPF / 反汇编 | 69 |
| Assets 资源与配置 | 41 |
| 根目录 / 其它 | 13 |
| 文档 | 2 |

## 使用边界

本仓库收录上游文件仅用于**公开源码参考、平台节点适配研究与许可归属标注**。
本应用（`app/`）是独立实现：不复用上游反编译产物作为应用代码，不沿用其签名密钥，
不使用原包名 `com.omarea.vtools`，也不冒充官方新版本。上游仓库未设置官网
（GitHub `homepage` 为空），官方资料以其 README、LICENSE、docs/ 与 Releases 为准。
