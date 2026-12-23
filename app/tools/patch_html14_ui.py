#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.4 UI：修复标题竖排、内存 0 B、pill 溢出、空值引导，补版本与新页入口。"""
import re
P = "assets/index.html"
t = open(P, encoding="utf-8").read()

def rep(a, b, cnt=1, must=True):
    global t
    if a in t:
        t = t.replace(a, b, cnt)
        return
    lines = a.split("\n")
    pat = r"\n".join(r"[ \t]*" + re.escape(ln.lstrip()) for ln in lines)
    m = re.search(pat, t)
    if m:
        t = t[:m.start()] + b + t[m.end():]
        return
    if must:
        raise SystemExit("ANCHOR: " + a[:170].replace("\n", " "))

# ================= 顶部竖排修复 =================
rep(""".top{padding:24px 18px 10px;display:flex;align-items:center;gap:10px}""",
""".top{padding:24px 18px 10px;display:flex;align-items:center;gap:10px;flex-wrap:nowrap;min-width:0;overflow:hidden}
@media (max-width:380px){
  .top{padding:18px 12px 8px;gap:7px}
  .top b{font-size:14px;letter-spacing:0}
  .top .lg{width:30px;height:30px;border-radius:10px}
  .top .pill{font-size:9.5px;padding:4px 7px;max-width:44%}
}
body[data-font="large"] .top b{font-size:15px;letter-spacing:0}
body[data-font="large"] .top .pill{font-size:9.5px;padding:4px 8px;max-width:42%}""")

rep(""".top b{font-size:16px;letter-spacing:.5px;color:var(--txt)}""",
""".top b{font-size:16px;letter-spacing:.5px;color:var(--txt);white-space:nowrap;flex:0 0 auto}""")

rep(""".pill{display:inline-flex;align-items:center;gap:5px;font-size:10.5px;padding:5px 10px;border-radius:20px;background:rgba(255,255,255,.07);color:var(--mut);border:1px solid var(--line);white-space:nowrap;cursor:pointer}""",
""".pill{display:inline-flex;align-items:center;gap:5px;font-size:10.5px;padding:5px 10px;border-radius:20px;background:rgba(255,255,255,.07);color:var(--mut);border:1px solid var(--line);white-space:nowrap;cursor:pointer;flex:0 1 auto;min-width:0;max-width:48%;overflow:hidden;text-overflow:ellipsis}""")

# pill 文案缩短，避免把标题挤竖
rep("""  if(r){p.className='pill ok';p.innerHTML='<span class="dot"></span>Root 已授权 · '+(S.root.manager||'');}""",
"""  if(r){p.className='pill ok';p.innerHTML='<span class="dot"></span>Root 已授权';}""")

# ================= 内存空值 helper =================
rep("function gpuMhz(hz){", """function memUsedStr(){return (S.mem&&S.mem.total>0)?fmtB(S.mem.used):'—';}
function memTotalStr(){return (S.mem&&S.mem.total>0)?fmtB(S.mem.total):'—';}
function memPct(){return (S.mem&&S.mem.total>0)?Math.min(100,S.mem.used/S.mem.total*100):0;}
function memNote(){return (S.mem&&S.mem.total>0)?('共 '+fmtB(S.mem.total)):'/proc/meminfo 未读到';}
function gpuMhz(hz){""")

rep("""+metric('memory','内存已用',fmtB(S.mem.used),'',S.mem.total?S.mem.used/S.mem.total*100:0,'共 '+fmtB(S.mem.total))""",
"""+metric('memory','内存已用',memUsedStr(),'',memPct(),memNote())""")

rep("""+metric('memory','内存已用',fmtB(S.mem.used),'MB',S.mem.total?S.mem.used/S.mem.total*100:0,'共 '+fmtB(S.mem.total))""",
"""+metric('memory','内存已用',memUsedStr(),'',memPct(),memNote())""")

rep("""  a.push('','【内存】'+fmtB(S.mem.used)+' / '+fmtB(S.mem.total));""",
"""  a.push('','【内存】'+memUsedStr()+' / '+memTotalStr());""")

rep("""  a.push('内存已用,"'+fmtB(S.mem.used)+'"');""",
"""  a.push('内存已用,"'+memUsedStr()+'"');""")

# ================= 版本 =================
rep("SCENE LITE · v1.3.0", "SCENE LITE · v1.4.0")
rep("v1.3.0 · 独立实现的性能调度工具", "v1.4.0 · 独立实现的性能调度工具")
rep("版本：1.3.0", "版本：1.4.0")
rep("'版本','1.3.0 (4)'", "'版本','1.4.0 (5)'")
rep("<h4>v1.3.0 更新</h4>", "<h4>v1.4.0 更新</h4>")
rep("<h4>v1.3.0 之前的更新</h4>", "<h4>v1.3.0 及更早</h4>")
rep("""  h+='<div class="card"><h4>v1.4.0 更新</h4><p>· 重写 GPU""",
"""  h+='<div class="card"><h4>v1.4.0 更新</h4><p>· 修复真机回归：v1.3 把 6 段采集拼成一条长命令，嵌套引号经 su -c 二次解析后让 shell 提前退出，导致只有 CPU 有值、GPU/电池/温度/内存全丢。现在拆成 6 条独立短命令并发执行，单段失败不影响其它<br>· 全部消除嵌套双引号，复杂判断移到前端；GPU 候选路径由前端择取<br>· 新增「采集诊断」页：逐段显示引擎 / 退出码 / 耗时 / 输出长度 / 原始输出，单段可重跑<br>· 新增「节点读取」页：输入任意 sysfs 路径直接读值，内置常用节点<br>· 新增「历史曲线」页：CPU / GPU 频率、温度、电量多线趋势<br>· 修复大字号下顶部标题被挤成竖排；内存读不到显示「—」而非 0 B；空值卡片可点进诊断</p></div>';
  h+='<div class="card"><h4>v1.4.0 之前的更新</h4><p>· 重写 GPU""")

# ================= 路由 / 归类 / 入口 =================
rep("""  else if(k==='probe')renderProbe();
  else renderHome();""",
"""  else if(k==='probe')renderProbe();
  else if(k==='diag')renderDiag();
  else if(k==='node')renderNode();
  else if(k==='history')renderHistory();
  else renderHome();""")

rep("""      'perm','props','network','tools','shortcuts','appinfo','files','freqs','probe'].indexOf(root)>=0&&t.k==='me'""",
"""      'perm','props','network','tools','shortcuts','appinfo','files','freqs','probe',
      'diag','node','history'].indexOf(root)>=0&&t.k==='me'""")

rep("""  var items=[
    ['cpu','全核频率实时','所有 CPU / GPU 频率 · 实时刷新','#/freqs'],""",
"""  var items=[
    ['cpu','全核频率实时','所有 CPU / GPU 频率 · 实时刷新','#/freqs'],
    ['check','采集诊断','6 段命令状态 / 引擎 / 耗时 / 原始输出','#/diag'],
    ['terminal','节点读取','输入任意 sysfs 路径直接读值','#/node'],
    ['chart','历史曲线','CPU / GPU / 温度 / 电量趋势','#/history'],""")

# 概览快捷入口 +3
rep("""   +quick('refresh','重新检测','javascript:reDetect()')
   +'</div>';""",
"""   +quick('refresh','重新检测','javascript:reDetect()')
   +quick('check','采集诊断','#/diag')
   +quick('terminal','节点读取','#/node')
   +quick('chart','历史曲线','#/history')
   +'</div>';""")
rep("""  h+='<div class="sec">快捷入口<i></i><em>12 项</em></div><div class="grid g3">'""",
"""  h+='<div class="sec">快捷入口<i></i><em>15 项</em></div><div class="grid g3">'""")

# 概览空值卡片：点击进诊断（给 metric 增加可选 onclick 太侵入，改用卡片下方引导条）
rep("""  h+='<div class="wrap"><div class="sec">性能模式<i></i><em>写入需 Root · 二次确认</em></div><div class="modes">';""",
"""  if(!S.gpu.cur || !S.cpu.maxTemp || !S.mem.total || !S.bat.level){
    var miss=[];
    if(!S.gpu.cur)miss.push('GPU');
    if(!S.cpu.maxTemp)miss.push('温度');
    if(!S.mem.total)miss.push('内存');
    if(!S.bat.level)miss.push('电池');
    h+='<div class="note warn clickable" onclick="go(\\'#/diag\\')">'+ic('warn')+'<div><b>'+esc(miss.join(' / '))+' 未读到数据</b><br>点这里打开采集诊断，看是哪一段命令没返回；也可在「节点读取」里手动试路径。</div></div>';
  }
  h+='<div class="wrap"><div class="sec">性能模式<i></i><em>写入需 Root · 二次确认</em></div><div class="modes">';""")

# 电池页旧文案
rep("""d.src?('来源 '+d.src):'scale 100'""",
"""d.src?('来源 '+d.src):'点刷新读取节点'""")

# ================= CSS =================
css = r'''
/* ===== v1.4：诊断 / 节点 / 历史 ===== */
.note.clickable{cursor:pointer}
.note.clickable:active{opacity:.75}
.diagRow{background:var(--card);border:1px solid var(--line);border-radius:13px;padding:11px 12px;margin-bottom:8px}
.diagRow.bad{border-color:rgba(255,133,133,.35);background:rgba(255,133,133,.05)}
.diagH{display:flex;align-items:center;gap:8px}
.diagH b{font-size:12px;color:var(--txt);flex:1;min-width:0}
.diagH .st{font-size:9.5px;font-weight:800;padding:3px 8px;border-radius:8px;background:rgba(76,235,208,.16);color:var(--cy)}
.diagRow.bad .diagH .st{background:rgba(255,133,133,.16);color:var(--rd)}
.diagMeta{display:flex;flex-wrap:wrap;gap:5px;margin-top:8px}
.diagMeta span{font-size:9.5px;color:var(--mut);background:rgba(255,255,255,.05);padding:3px 7px;border-radius:6px}
.diagPre{font:10px/1.6 ui-monospace,Menlo,monospace;color:#b9d6ff;background:#070c18;border:1px solid var(--line);border-radius:9px;padding:9px;white-space:pre-wrap;word-break:break-all;max-height:150px;overflow:auto;margin-top:8px}
.nodeChips{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}
.nodeChips span{font-size:10px;padding:5px 9px;border-radius:9px;background:rgba(111,168,255,.13);color:var(--bl);cursor:pointer}
.nodeChips span:active{opacity:.7}
.histLegend{display:flex;flex-wrap:wrap;gap:10px;margin-top:8px;font-size:10px;color:var(--mut)}
.histLegend i{display:inline-block;width:9px;height:3px;border-radius:2px;vertical-align:middle;margin-right:4px}
'''
rep("</style>", css + "\n</style>")

open(P, "w", encoding="utf-8").write(t)
print("UI14 PATCHED | topbar nowrap:", "white-space:nowrap;flex:0 0 auto" in t,
      "| mem helper:", "function memUsedStr()" in t,
      "| routes:", "k==='diag'" in t and "k==='node'" in t and "k==='history'" in t,
      "| v1.4.0:", "v1.4.0" in t)
