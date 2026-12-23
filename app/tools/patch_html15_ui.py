#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.5 UI：版本号、新页路由/归类/入口、GPU 内核字段展示、CSS。"""
import re
P = "assets/index.html"
t = open(P, encoding="utf-8").read()

def rep(a, b, cnt=1, must=True):
    global t
    if a in t:
        t = t.replace(a, b, cnt); return
    lines = a.split("\n")
    pat = r"\n".join(r"[ \t]*" + re.escape(ln.lstrip()) for ln in lines)
    m = re.search(pat, t)
    if m:
        t = t[:m.start()] + b + t[m.end():]; return
    if must:
        raise SystemExit("ANCHOR: " + a[:170].replace("\n", " "))

# ================= 版本 =================
rep("SCENE LITE · v1.4.0", "SCENE LITE · v1.5.0")
rep("v1.4.0 · 独立实现的性能调度工具", "v1.5.0 · 独立实现的性能调度工具")
rep("版本：1.4.0", "版本：1.5.0")
rep("'版本','1.4.0 (5)'", "'版本','1.5.0 (6)'")
rep("<h4>v1.4.0 更新</h4>", "<h4>v1.5.0 更新</h4>")
rep("<h4>v1.4.0 之前的更新</h4>", "<h4>v1.4.0 及更早</h4>")
rep("""  h+='<div class="card"><h4>v1.5.0 更新</h4><p>· 修复真机回归""",
"""  h+='<div class="card"><h4>v1.5.0 更新</h4><p>· 整合 GitHub 上游星野Scene 开源工程的核心源码与文档到本仓库 references/，App 内新增「上游核心」页可浏览 585 个核心文件清单<br>· 调研并整合 Shizuku / KernelSU / Magisk / APatch / Kernel Adiutor / SmartPack / LibChecker 等开源玩机工具的常见能力，新增「性能配置」与「开源生态」页<br>· GPU 采集扩展 KGSL 内核侧字段：型号、负载百分比、clock_mhz、freq_table_mhz、devfreq 调速器、GPU 温度、min/max_clock_mhz，以及 Mali 利用率<br>· 采集段由 6 段增加到 7 段，新增系统级状态（刷新率、动画缩放、省电、固定性能、冻结器、温控状态）<br>· 性能配置页的写入操作均需二次确认，重启后可能失效；本应用不提供 Root 方案</p></div>';
  h+='<div class="card"><h4>v1.5.0 之前的更新</h4><p>· 修复真机回归""")

# ================= 路由 / 归类 / 入口 =================
rep("""  else if(k==='history')renderHistory();
  else renderHome();""",
"""  else if(k==='history')renderHistory();
  else if(k==='tweaks')renderTweaks();
  else if(k==='ecosystem')renderEcosystem();
  else if(k==='upstream')renderUpstream();
  else renderHome();""")

rep("""      'diag','node','history'].indexOf(root)>=0&&t.k==='me'""",
"""      'diag','node','history','tweaks','ecosystem','upstream'].indexOf(root)>=0&&t.k==='me'""")

rep("""  var items=[
    ['cpu','全核频率实时','所有 CPU / GPU 频率 · 实时刷新','#/freqs'],""",
"""  var items=[
    ['bolt','性能配置','刷新率 / 动画 / 省电 / 性能模式 · Shizuku 可调','#/tweaks'],
    ['info','开源生态','GitHub 玩机工具调研与许可清单','#/ecosystem'],
    ['terminal','上游核心','星野Scene 开源工程核心源码清单','#/upstream'],
    ['cpu','全核频率实时','所有 CPU / GPU 频率 · 实时刷新','#/freqs'],""")

rep("""   +quick('chart','历史曲线','#/history')
   +'</div>';""",
"""   +quick('chart','历史曲线','#/history')
   +quick('bolt','性能配置','#/tweaks')
   +quick('info','开源生态','#/ecosystem')
   +quick('terminal','上游核心','#/upstream')
   +'</div>';""")
rep("""  h+='<div class="sec">快捷入口<i></i><em>15 项</em></div><div class="grid g3">'""",
"""  h+='<div class="sec">快捷入口<i></i><em>18 项</em></div><div class="grid g3">'""")

# ================= GPU 内核字段展示 =================
# 概览实时指标：GPU 卡片脚注补充型号/负载
rep("""    +metric('gpu','GPU 当前频率',gpuVal(),'MHz',gpuPct(),gpuNote())""",
"""    +metric('gpu','GPU 当前频率',gpuVal(),'MHz',gpuPct(),gpuExtraNote())""")

helpers = r'''function gpuExtraNote(){
  var g=S.gpu||{},a=[];
  if(g.model)a.push(g.model);
  if(g.busy!=null)a.push('负载 '+g.busy+'%');
  if(g.governor)a.push(g.governor);
  if(a.length)return a.join(' · ').slice(0,64);
  return gpuNote();
}
'''
rep("function gpuMhz(hz){", helpers + "\nfunction gpuMhz(hz){")

# 全核频率页 GPU 大卡补字段
rep("""   +'<span>KGSL '+esc(g.kgslList||'—')+'</span></div>';""",
"""   +'<span>KGSL '+esc(g.kgslList||'—')+'</span>'
   +'<span>型号 '+esc(g.model||'—')+'</span>'
   +'<span>负载 '+esc(g.busy!=null?g.busy+'%':'—')+'</span>'
   +'<span>调速器 '+esc(g.governor||'—')+'</span>'
   +'<span>GPU 温度 '+esc(g.temp!=null?g.temp+'°C':'—')+'</span>'
   +'<span>Mali 利用率 '+esc(g.util!=null?g.util:'—')+'</span></div>';""")

# 节点探测页 GPU 卡片补字段
rep("""   +kv('devfreq 目录',g.devfreqList||'—')
   +kv('KGSL 目录',g.kgslList||'—')+'</div>';""",
"""   +kv('devfreq 目录',g.devfreqList||'—')
   +kv('KGSL 目录',g.kgslList||'—')
   +kv('内核型号',g.model||'—')
   +kv('负载 / 调速器',(g.busy!=null?g.busy+'%':'—')+' / '+(g.governor||'—'))
   +kv('GPU 温度',g.temp!=null?g.temp+'°C':'—')
   +kv('可用档位',g.list.length?g.list.length+' 档':'节点未提供')+'</div>';""")

# 采集诊断页解析结果补充
rep("""   +kv('GPU',gpuVal()+' MHz · '+esc(S.gpu.path||'无路径'))""",
"""   +kv('GPU',gpuVal()+' MHz · '+esc(S.gpu.path||'无路径'))
   +kv('GPU 内核',esc(S.gpu.model||'—')+' · '+(S.gpu.busy!=null?S.gpu.busy+'%':'—')+' · '+esc(S.gpu.governor||'—'))""")

# ================= CSS =================
css = r'''
/* ===== v1.5：性能配置 / 生态 / 上游 ===== */
.ecoRow{background:var(--card);border:1px solid var(--line);border-radius:13px;padding:11px 12px;margin-bottom:8px}
.ecoH{display:flex;align-items:center;gap:8px}
.ecoH b{font-size:12px;color:var(--txt);flex:1;min-width:0;word-break:break-all}
.ecoH .star{font-size:10px;color:var(--or);white-space:nowrap}
.ecoP{font-size:10.5px;color:var(--mut);line-height:1.6;margin-top:5px}
.ecoMeta{display:flex;flex-wrap:wrap;gap:5px;margin-top:7px}
.ecoMeta span{font-size:9.5px;color:var(--mut);background:rgba(255,255,255,.05);padding:3px 7px;border-radius:6px}
.ecoMeta span.lic{background:rgba(76,235,208,.14);color:var(--cy)}
.coreGrp{margin-bottom:10px}
.coreGrp h4{margin:0 0 6px;font-size:12.5px;font-weight:750;color:var(--txt)}
.coreFile{font:10px/1.7 ui-monospace,Menlo,monospace;color:var(--bl);word-break:break-all;padding:4px 0;border-bottom:1px dashed rgba(255,255,255,.06)}
.tweakVal{font-size:11px;color:var(--cy);font-weight:700}
'''
rep("</style>", css + "\n</style>")

open(P, "w", encoding="utf-8").write(t)
print("UI15 | v1.5.0:", "v1.5.0" in t, "| routes:", "k==='tweaks'" in t,
      "| helpers:", "function gpuExtraNote()" in t, "| 18 items:", "18 项" in t)
