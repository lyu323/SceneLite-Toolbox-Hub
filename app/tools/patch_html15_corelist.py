#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 App 内嵌的上游清单替换为归档完整清单导出的「高价值子集」，并标注总数。"""
import json, re

P = "assets/index.html"
t = open(P, encoding="utf-8").read()

files = json.load(open("/data/workspace/out/core_full_list.json"))

def grp(p):
    if p.startswith("app/src/main/java/"): return "Java 源码（代表文件）"
    if p.startswith("app/src/main/assets/kr-script/"): return "kr-script 平台脚本"
    if p.startswith("app/src/main/assets/"): return "Assets 资源与配置"
    if p.startswith("app/src/main/res/"): return "Android 资源"
    if p.startswith("native/"): return "Native / BPF / 反汇编"
    if p.startswith("tools/"): return "工程还原工具"
    if p.startswith("docs/"): return "文档"
    return "根目录 / 其它"

G = {}
java = 0
for p in files:
    g = grp(p)
    if g == "Java 源码（代表文件）":
        java += 1
        if java > 24:      # 混淆类名无浏览价值，只放代表
            continue
    if g == "Android 资源" and "/res/" in p:
        continue           # 大量自动生成的资源文件不进 App 清单，仅保留清单目录内的少数文件
    G.setdefault(g, []).append(p)

sel = sum(len(v) for v in G.values())
print("archive core files:", len(files), "| app list:", sel, "| groups:", len(G))

new_const = ("var CORE_TOTAL=" + str(len(files)) + ";\nvar CORE_SELECTED=" + str(sel)
             + ";\nvar CORE_GROUPS=" + json.dumps(G, ensure_ascii=False) + ";")
# 用函数式替换，避免替换串里的反斜杠被二次解析
t2 = re.sub(r'var CORE_GROUPS=(\{.*?\});',
            lambda m: new_const, t, count=1, flags=re.S)
assert t2 != t
t = t2

# 页面文案：区分「归档总数」与「App 内清单数」
t = t.replace("'本仓库 references/upstream-core/ 收录以下 '+coreCount()+' 个核心文件；完整归档见 references/upstream-full.tar.gz。',",
              "'本仓库 references/upstream-core/ 收录 '+CORE_TOTAL+' 个核心文件；完整归档见 references/upstream-full.tar.gz。',\n    'App 内展示其中 '+CORE_SELECTED+' 条高价值清单（混淆 Java 类与自动生成资源仅留代表）。',")
t = t.replace("这里按类别浏览清单，可搜索、复制与导出；核心平台脚本知识已用于本应用的节点适配。",
              "这里按类别浏览高价值清单，可搜索、复制与导出；核心平台脚本知识已用于本应用的节点适配。")
t = t.replace("+kv('核心文件',cnt+' 个')",
              "+kv('归档核心文件',CORE_TOTAL+' 个')\n   +kv('App 内清单',CORE_SELECTED+' 条')")
t = t.replace("'+cnt+' 个核心文件 + 完整源码归档", "'+CORE_TOTAL+' 个核心文件 + 完整源码归档")

open(P, "w", encoding="utf-8").write(t)
print("CORELIST15 | CORE_TOTAL:", "var CORE_TOTAL=" in t,
      "| selected:", "var CORE_SELECTED=" in t,
      "| html size:", len(t))
