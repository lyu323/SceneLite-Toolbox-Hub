#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.7 增量：Shizuku 档专属「增强采集」（多条只读 dumpsys），让第 2 档有独占可用能力。"""
P = "assets/index.html"
t = open(P, encoding="utf-8").read()

def rep(a, b, must=True):
    global t
    if must and a not in t:
        raise SystemExit("ANCHOR: " + a[:190].replace("\n", " "))
    t = t.replace(a, b, 1)

rep("""  {n:'命令终端（Shizuku 引擎执行）',t:2,u:'#/term'},""",
"""  {n:'命令终端（Shizuku 引擎执行）',t:2,u:'#/term'},
  {n:'Shizuku 增强采集（dumpsys 组）',t:2,u:'#/tier'},""")

EXTRA = r'''
/* v1.7：Shizuku 档专属增强采集（只读） */
function tierDeepProbe(){
  if(!guardTier(2,'Shizuku 增强采集',
    '一次执行多条只读 dumpsys 命令，需要 ADB / Shell 级权限；不会写入任何系统设置。'))return;
  var cmd='echo ===DEEP===; dumpsys thermalservice 2>/dev/null | head -35; '
    +'echo ---MEM---; dumpsys meminfo 2>/dev/null | head -28; '
    +'echo ---BAT---; dumpsys battery 2>/dev/null | head -22; '
    +'echo ---GPU---; dumpsys SurfaceFlinger --display-id 2>/dev/null | head -12; echo ===DEEP_END===';
  toast('增强采集已提交…');
  sh(cmd,function(r){
    var txt=String(r.out||'')+(r.err?'\n[stderr] '+r.err:'');
    if(!txt.trim())txt='（无输出，检查 Shizuku 服务是否运行）';
    S.deepProbe=txt;
    openSheet('<h3>Shizuku 增强采集</h3><div class="sSub">引擎 '+esc(r.mode||'auto')
      +' · 退出码 '+esc(r.code)+' · '+txt.length+' 字符 · 全部只读</div>'
      +'<pre class="code">'+esc(txt.slice(0,9000))+'</pre>'
      +'<div class="btnRow"><button class="btn pri" onclick="copyStr('+jsq(txt.slice(0,9000))+')">复制</button>'
      +'<button class="btn" onclick="dlSave(\'Shizuku增强采集\',S.deepProbe,\'txt\')">导出</button>'
      +'<button class="btn" onclick="closeSheet()">关闭</button></div>');
  },'auto');
}
'''
rep("/* ================= 启动 ================= */", EXTRA + "/* ================= 启动 ================= */")

rep("""  h+='<div class="card"><h4>如何升档</h4>'""",
"""  h+='<div class="card"><h4>Shizuku 档专属能力<i></i><em>只读</em></h4>'
   +'<div class="hint" style="margin-bottom:8px">一次汇总温控服务、内存、电池与显示层的 dumpsys 信息，可复制或导出。基础档不可执行，Shizuku / Root 档可用。</div>'
   +'<div class="btnRow"><button class="btn '+(canTier(2)?'pri':'')+'" onclick="tierDeepProbe()">'
   +(canTier(2)?'':'🔒 ')+'运行增强采集</button>'
   +'<button class="btn" onclick="go(\\'#/diag\\')">采集诊断</button></div></div>';
  h+='<div class="card"><h4>如何升档</h4>'""")

open(P, "w", encoding="utf-8").write(t)
print("EXTRA17 | deep probe:", "function tierDeepProbe()" in t, "| cap:", "Shizuku 增强采集（dumpsys 组）" in t)
