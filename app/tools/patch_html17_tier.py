#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.7：三档权限真正生效
基础(1) 只能看 / Shizuku(2) 更多权限 / Root(3) 开放所有权限。
引入 tier()/guardTier()，把所有写入与执行入口接入档位门禁，并支持手动限制档位上限。
"""
import re

P = "assets/index.html"
t = open(P, encoding="utf-8").read()

def rep(a, b, cnt=1, must=True):
    global t
    if must and a not in t:
        raise SystemExit("ANCHOR: " + a[:190].replace("\n", " "))
    t = t.replace(a, b, cnt)

# ============ 1. 档位定义与 API ============
TIER_API = r'''
/* ================= v1.7：三档权限档位 ================= */
var TIERS=[
 {t:1,k:'basic',n:'基础模式',d:'零权限 · 只能看',c:'warn',i:'info',
  li:['CPU / GPU / 温度 / 内存 / 电池 只读','节点探测、节点读取、采集诊断','历史曲线、性能报告与清单导出','全部写入与命令执行被锁定']},
 {t:2,k:'shizuku',n:'Shizuku 模式',d:'ADB / Shell 级 · 更多权限',c:'cy',i:'shield',
  li:['基础模式全部能力','完整读取 sysfs / proc / dumpsys','性能配置：刷新率 / 动画 / 省电 / 冻结器','命令终端（Shizuku 引擎执行）','应用权限、签名、网络与温控策略']},
 {t:3,k:'root',n:'Root 模式',d:'超级用户 · 开放所有权限',c:'or',i:'bolt',
  li:['前两档全部能力','CPU governor / 频率上限写入','GPU / 温控 sysfs 节点写入','场景与性能模式一键切换','以 Root 引擎执行任意命令']}
];
function tierReal(){return rootOK()?3:(shizukuOK()?2:1);}
function tierCap(){var c=S.tierCap;return (c==='auto'||c==null)?3:(Number(c)||3);}
function tier(){return Math.min(tierReal(),tierCap());}
function tierName(n){for(var i=0;i<TIERS.length;i++)if(TIERS[i].t===n)return TIERS[i].n;return '基础模式';}
function tierObj(n){for(var i=0;i<TIERS.length;i++)if(TIERS[i].t===n)return TIERS[i];return TIERS[0];}
function tierShort(n){return n>=3?'ROOT':(n===2?'SHIZUKU':'BASIC');}
function canTier(n){return tier()>=n;}
function tierSet(c){
  S.tierCap=c;
  try{localStorage.setItem('scenelite_tiercap',String(c));}catch(e){}
  renderChips();renderCurrent();
  var msg=c==='auto'?'已恢复自动档位（跟随授权状态）':'已限制上限为 '+tierName(Number(c));
  toast(msg+' · 当前 '+tierName(tier()));
}
function tierSetByNum(n){
  var real=tierReal();
  if(n>real){tierSet('auto');return;}
  tierSet(n);
}
/* 档位门禁：不满足时弹出升级引导并返回 false */
function guardTier(min,what,desc){
  if(canTier(min))return true;
  var cur=tier(),real=tierReal(),cap=tierCap(),o=tierObj(min);
  var capped=cap<real;
  var head=capped?('当前被手动限制在「'+tierName(cap)+'」'):('当前为「'+tierName(cur)+'」');
  var body=capped?('该操作需要 '+tierName(min)+'，但你已在权限档位里主动限制了上限。解除限制即可使用，无需重新授权。'):
    ('该操作需要 '+tierName(min)+'。'+(min===2?'授权 Shizuku 后可解锁系统设置类写入，无需 Root。':
      '写入 sysfs 调频 / 温控节点需要真正的 Root（KernelSU / Magisk / APatch）。Shizuku 是 ADB / Shell 级权限，通常只能读取这些节点。'));
  var btns='<div class="btnRow"><button class="btn pri" style="flex:1 0 100%" onclick="closeSheet();go(\'#/tier\')">查看三档权限与能力矩阵</button></div>';
  if(capped){
    btns+='<div class="btnRow"><button class="btn" onclick="closeSheet();tierSet(\'auto\')">解除上限限制</button>'
      +'<button class="btn" onclick="closeSheet();tierSetByNum('+min+')">切到 '+esc(tierName(min))+'</button></div>';
  }else if(min===2&&!shizukuOK()){
    btns+='<div class="btnRow"><button class="btn pri" onclick="closeSheet();reqShizuku()">申请 Shizuku 授权</button>'
      +'<button class="btn" onclick="closeSheet();go(\'#/shizuku\')">授权明细</button></div>';
  }else if(min===3&&!rootOK()){
    btns+='<div class="btnRow"><button class="btn pri" onclick="closeSheet();reqRoot()">申请 Root 授权</button>'
      +'<button class="btn" onclick="closeSheet();go(\'#/perm\')">权限中心</button></div>';
  }
  btns+='<div class="btnRow"><button class="btn" onclick="closeSheet()">取消</button></div>';
  openSheet('<h3>'+esc(head)+'</h3><div class="sSub">'+esc(what||'该功能暂不可用')+'</div>'
   +'<div class="tierNow"><span class="pill '+esc(tierObj(cur).c)+'"><span class="dot"></span>'+esc(tierName(cur))+'</span>'
   +'<span class="ar">→</span><span class="pill '+esc(o.c)+'"><span class="dot"></span>需要 '+esc(o.n)+'</span></div>'
   +'<div class="note">'+ic('info')+'<div>'+esc(body)+'</div></div>'
   +(desc?'<div class="note warn">'+ic('warn')+'<div>'+esc(desc)+'</div></div>':'')
   +btns);
  return false;
}
'''
rep("function rootOK(){var r=rootState();return !!r.granted;}",
    "function rootOK(){var r=rootState();return !!r.granted;}\n" + TIER_API)

# ============ 2. needRoot 改为档位门禁 ============
start = t.find("function needRoot(){")
end = t.find("function openRootManager(", start)
assert start > 0 and end > start
rep(t[start:end], """function needRoot(){
  return guardTier(3,'写入 sysfs 调频 / 温控节点',
    '不当设置可能导致卡顿、发热或耗电异常；写入重启后可能失效。');
}
""")

# ============ 3. openConfirm 支持自定义警示 ============
rep("""function openConfirm(title,msg,onOk,okText){
  window.__confirmCb=onOk;
  openSheet('<h3>'+esc(title)+'</h3><div class="sSub">'+esc(msg)+'</div>'
   +'<div class="note warn">'+ic('warn')+'<div>写入系统节点需要 Root 权限，重启后可能失效。不当设置可能导致卡顿、发热或耗电异常，请确认后再继续。</div></div>'""",
"""function openConfirm(title,msg,onOk,okText,warn){
  window.__confirmCb=onOk;
  openSheet('<h3>'+esc(title)+'</h3><div class="sSub">'+esc(msg)+'</div>'
   +'<div class="note warn">'+ic('warn')+'<div>'+esc(warn||('写入操作需要对应权限，重启后可能失效。不当设置可能导致卡顿、发热或耗电异常，请确认后再继续。'))+'</div></div>'""")

rep("""    },'确认写入');}""", """    },'确认写入','Root 引擎写入 sysfs 节点，重启后可能失效；不当设置可能导致发热或耗电异常。');}""") if False else None

# applyWrite 自定义警示
rep("""function(){sh(cmd,function(r){toast(r.ok?'写入命令已提交':'写入失败：'+(r.err||'未知'));addLog(cmd,'root');showOut(r);},'root');},okText||'确认写入');""",
"""function(){sh(cmd,function(r){toast(r.ok?'写入命令已提交':'写入失败：'+(r.err||'未知'));addLog(cmd,'root');showOut(r);},'root');},okText||'确认写入','Root 引擎写入 sysfs 节点，重启后可能失效；不当设置可能导致发热或耗电异常。');""")

# ============ 4. sysWrite 用 2 档（Shizuku 可用） ============
i0 = t.find('function sysWrite(i){')
i1 = t.find('function renderTweaks(){', i0)
assert i0 > 0 and i1 > i0
new_fn = r"""function sysWrite(i){
  var k=TWEAKS[i];if(!k)return;
  if(!guardTier(2,k.n,'这是系统设置写入，Shizuku 的 ADB / Shell 权限即可执行，不需要 Root。'))return;
  var mode=tier()>=3?'Root':'Shizuku';
  openConfirm('确认执行 · '+k.n,
    '权限档位：'+tierName(tier())+'\n执行引擎：'+mode+'\n作用：'+k.d+'\n\n命令：\n'+k.c,
    function(){
      sh(k.c,function(r){
        toast(r.ok?'已提交：'+k.n:'执行失败：'+(r.err||'未知'));
        setTimeout(function(){refreshAll(function(){if(path()==='tweaks')renderTweaks();});},700);
      },'auto');
    },'确认写入','系统设置写入，重启后可能失效；不当设置可能导致耗电异常或界面突兀，建议先记录当前值。');
}
"""
t = t[:i0] + new_fn + t[i1:]

# 性能配置页顶部显示档位与可用提示
rep("""  h+='<div class="wrap"><div class="note">'+ic('info')+'<div>整合 GitHub 上 Shizuku 系玩机工具的常见能力：刷新率、动画缩放、省电与性能模式、缓存冻结。状态全部只读采集；每个写入都有二次确认，重启后可能失效。</div></div>';""",
"""  h+='<div class="wrap"><div class="tierBar"><span class="pill '+esc(tierObj(tier()).c)+'"><span class="dot"></span>'+esc(tierName(tier()))+'</span>'
   +'<span>本页需要 Shizuku 档 · '+(canTier(2)?'已解锁 '+TIERS[1].li.length+' 项写入':'未解锁，点右上「权限档位」升级')+'</span></div>';
  h+='<div class="note">'+ic('info')+'<div>整合 GitHub 上 Shizuku 系玩机工具的常见能力：刷新率、动画缩放、省电与性能模式、缓存冻结。状态全部只读采集；每个写入都有二次确认，重启后可能失效。</div></div>';""")

# ============ 5. 命令终端按档位 ============
rep("""function termRun(mode){
  var c=$('termIn').value.trim();if(!c){toast('请输入命令');return;}
  $('termOut').textContent='执行中…';""",
"""function termRun(mode){
  var need=(mode==='root')?3:2;
  if(!guardTier(need,mode==='root'?'以 Root 执行命令':'命令终端执行',
    '基础模式只能查看数据，不执行任何 Shell 命令。'))return;
  var c=$('termIn').value.trim();if(!c){toast('请输入命令');return;}
  $('termOut').textContent='执行中…';""")

# 终端页按钮随档位置灰
rep("""   +'<div class="btnRow"><button class="btn pri" onclick="termRun()">'+ic('play','s')+' 执行</button>'
   +'<button class="btn" onclick="termRun(\\'root\\')">以 Root 执行</button>'""",
"""   +'<div class="tierBar"><span class="pill '+esc(tierObj(tier()).c)+'"><span class="dot"></span>'+esc(tierName(tier()))+'</span>'
   +'<span>'+(canTier(2)?'终端已解锁':'基础模式只能看，点「权限档位」升级')+'</span></div>'
   +'<div class="btnRow"><button class="btn '+(canTier(2)?'pri':'')+'" onclick="termRun()">'+ic('play','s')+' 执行</button>'
   +'<button class="btn" onclick="termRun(\\'root\\')">'+(canTier(3)?'':'🔒 ')+'以 Root 执行</button>'""")

# ============ 6. 顶栏 / 首页 / 我的 显示档位 ============
rep("""  if(r){p.className='pill ok';p.innerHTML='<span class="dot"></span>Root 已授权';}
  else if(s){p.className='pill ok';p.innerHTML='<span class="dot"></span>Shizuku 已授权 · 只读';}
  else{p.className='pill warn';p.innerHTML='<span class="dot"></span>未授权 / 只读';}""",
"""  var tr=tier(),o=tierObj(tr);
  p.className='pill '+o.c;
  p.innerHTML='<span class="dot"></span>'+esc(o.n)+(tr<tierReal()?' · 已限制':'');""")

rep("""   +'<div>'+ic('info','s')+' Android '+(dev['ro.build.version.release']||'—')+' · '+esc(S.arch)+'</div></div></div>'""",
"""   +'<div>'+ic('info','s')+' Android '+(dev['ro.build.version.release']||'—')+' · '+esc(S.arch)+'</div>'
   +'<div>'+ic('shield','s')+' 权限档位 '+esc(tierName(tier()))+' · '+esc(tierShort(tier()))+'</div></div></div>'""")

rep("""  var r=rootOK(),mode=execMode();
  var h='<div class="wrap"><div class="sec" style="margin-top:8px">权限与引擎<i></i></div>'""",
"""  var r=rootOK(),mode=execMode(),tr=tier();
  var h='<div class="wrap"><div class="sec" style="margin-top:8px">权限与引擎<i></i></div>'
   +'<div class="card tight" style="display:flex;gap:9px;align-items:center"><span class="pill '+esc(tierObj(tr).c)+'"><span class="dot"></span>当前 '+esc(tierName(tr))+'</span>'
   +'<span style="flex:1"></span><button class="btn sm" onclick="go(\\'#/tier\\')">三档权限 ›</button></div>'""")

# ============ 7. 路由 / dock 归类 / 入口 ============
rep("""  else if(k==='diff')renderDiff();
  else renderHome();""",
"""  else if(k==='diff')renderDiff();
  else if(k==='tier')renderTier();
  else renderHome();""")
rep("""      'diag','node','history','tweaks','ecosystem','upstream','perf','diff'].indexOf(root)>=0&&t.k==='me'""",
"""      'diag','node','history','tweaks','ecosystem','upstream','perf','diff','tier'].indexOf(root)>=0&&t.k==='me'""")
rep("""   +quick('chart','采集对比','#/diff')
   +'</div>';""",
"""   +quick('chart','采集对比','#/diff')
   +quick('shield','权限档位','#/tier')
   +'</div>';""")
rep("""  h+='<div class="sec">快捷入口<i></i><em>20 项</em></div><div class="grid g3">'""",
"""  h+='<div class="sec">快捷入口<i></i><em>21 项</em></div><div class="grid g3">'""")
rep("""  var items=[
    ['settings','体验设置','简洁 / 低负载模式、采样间隔与数据管理','#/perf'],""",
"""  var items=[
    ['shield','权限档位','基础 / Shizuku / Root 三档，逐级解锁能力','#/tier'],
    ['settings','体验设置','简洁 / 低负载模式、采样间隔与数据管理','#/perf'],""")

# ============ 8. 版本 ============
rep("SCENE LITE · v1.6.0", "SCENE LITE · v1.7.0")
rep("v1.6.0 · 独立实现的性能调度工具", "v1.7.0 · 独立实现的性能调度工具")
rep("版本：1.6.0", "版本：1.7.0")
rep("'版本','1.6.0 (7)'", "'版本','1.7.0 (8)'")
rep("<h4>v1.6.0 更新</h4>", "<h4>v1.7.0 更新</h4>")
rep("<h4>v1.6.0 之前的更新</h4>", "<h4>v1.6.0 及更早</h4>")
rep("""  h+='<div class="card"><h4>v1.7.0 更新</h4><p>· 流畅度重做""",
"""  h+='<div class="card"><h4>v1.7.0 更新</h4><p>· 新增真正生效的三档权限：基础模式只能看、Shizuku 模式解锁更多权限、Root 模式开放所有权限<br>· Shizuku 档可直接使用性能配置（刷新率 / 动画 / 省电 / 冻结器）与命令终端，无需 Root<br>· 新增「权限档位」页：三档能力矩阵、当前档位判定、手动限制上限（Root 用户可主动降档防误写）、逐级升级引导<br>· 所有写入入口接入统一门禁，基础档锁定全部写入与 Shell 执行；顶栏 / 概览 / 我的 / 终端 / 性能配置同步显示档位<br>· 二次确认警示按档位区分（系统设置写入 vs sysfs 节点写入），不再一律提示「需要 Root」</p></div>';
  h+='<div class="card"><h4>v1.7.0 之前的更新</h4><p>· 流畅度重做""")

# ============ 9. 状态字段 + boot 读取 ============
rep("""  nodeFavs:[],diffA:-1,diffB:-1,""",
"""  nodeFavs:[],diffA:-1,diffB:-1,tierCap:'auto',diffManual:false,""")
rep("""  try{S.nodeFavs=JSON.parse(localStorage.getItem('scenelite_nodefavs')||'[]');}catch(e){S.nodeFavs=[];}
  if(!Array.isArray(S.nodeFavs))S.nodeFavs=[];""",
"""  try{S.nodeFavs=JSON.parse(localStorage.getItem('scenelite_nodefavs')||'[]');}catch(e){S.nodeFavs=[];}
  if(!Array.isArray(S.nodeFavs))S.nodeFavs=[];
  try{S.tierCap=localStorage.getItem('scenelite_tiercap')||'auto';}catch(e){S.tierCap='auto';}
  if(S.tierCap!=='auto'){S.tierCap=Math.min(3,Math.max(1,Number(S.tierCap)||3));}""")

# ============ 10. CSS ============
css = r'''
/* ===== v1.7：三档权限 ===== */
.pill.cy{background:rgba(76,235,208,.14);color:var(--cy);border-color:rgba(76,235,208,.3)}
.pill.or{background:rgba(255,178,107,.14);color:var(--or);border-color:rgba(255,178,107,.3)}
.tierBar{display:flex;align-items:center;gap:9px;background:var(--card);border:1px solid var(--line);
  border-radius:13px;padding:9px 11px;margin-bottom:9px}
.tierBar>span:last-child{font-size:10.5px;color:var(--mut);line-height:1.5}
.tierNow{display:flex;align-items:center;gap:8px;margin:8px 0 12px}
.tierNow .ar{color:var(--mut);font-size:13px}
.tierCard{border:1px solid var(--line);border-radius:16px;padding:13px;margin-bottom:9px;background:var(--card)}
.tierCard.cur{border-color:rgba(76,235,208,.5);background:linear-gradient(135deg,rgba(76,235,208,.09),var(--card))}
.tierCard.lock{opacity:.72}
.tierH{display:flex;align-items:center;gap:9px}
.tierH .ti{width:34px;height:34px;border-radius:11px;display:flex;align-items:center;justify-content:center;
  background:rgba(111,168,255,.14);color:var(--bl)}
.tierCard.cur .tierH .ti{background:rgba(76,235,208,.16);color:var(--cy)}
.tierH b{font-size:13px;color:var(--txt);flex:1}
.tierH .tag2{font-size:9.5px;letter-spacing:.5px;color:var(--mut)}
.tierD{font-size:10.5px;color:var(--mut);margin:7px 0}
.tierCard ul{margin:5px 0 8px;padding-left:17px}
.tierCard li{font-size:10.5px;color:var(--txt);line-height:1.8}
.tierCard li.no{color:var(--dim);text-decoration:line-through}
.tierFoot{display:flex;align-items:center;gap:7px;margin-top:7px}
.tierFoot .hint{flex:1}
'''
rep("</style>", css + "\n</style>")

open(P, "w", encoding="utf-8").write(t)
print("TIER17 | api:", "function guardTier(" in t, "| needRoot:", "return guardTier(3," in t,
      "| sysWrite:", "guardTier(2,k.n" in t, "| term:", "guardTier(need," in t,
      "| route:", "k==='tier'" in t, "| version:", "SCENE LITE · v1.7.0" in t)
