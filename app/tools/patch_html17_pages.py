#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.7：权限档位页（三档能力矩阵 + 手动上限 + 升级引导），并让权限中心的三档真正生效。"""
P = "assets/index.html"
t = open(P, encoding="utf-8").read()

def rep(a, b, cnt=1, must=True):
    global t
    if must and a not in t:
        raise SystemExit("ANCHOR: " + a[:190].replace("\n", " "))
    t = t.replace(a, b, cnt)

# ============ 1. 权限中心：三档与档位上限联动 ============
rep("""function loadPerm(){
  try{S.permMode=localStorage.getItem('scenelite_perm')||'';}catch(e){S.permMode='';}
  if(!S.permMode){
    S.permMode=rootOK()?'root':(shizukuOK()?'shizuku':'basic');
  }""",
"""function loadPerm(){
  var cap=S.tierCap;
  if(cap==='auto'||cap==null){
    S.permMode=rootOK()?'root':(shizukuOK()?'shizuku':'basic');
  }else S.permMode=['','basic','shizuku','root'][Number(cap)]||'basic';""")

rep("""function permPick(k){
  S.permMode=k;
  try{localStorage.setItem('scenelite_perm',k);}catch(e){}
  renderPerm();
}""",
"""function permPick(k){
  var n=k==='root'?3:(k==='shizuku'?2:1);
  if(n>tierReal()){
    S.tierCap='auto';
    try{localStorage.setItem('scenelite_tiercap','auto');}catch(e){}
    S.permMode=k;
    try{localStorage.setItem('scenelite_perm',k);}catch(e){}
    if(k==='shizuku')permApplyShizuku();else permApplyRoot();
    renderPerm();return;
  }
  try{localStorage.setItem('scenelite_perm',k);}catch(e){}
  tierSet(n);
}""")

rep("""  var active=rootOK()?'root':(shizukuOK()?'shizuku':'basic');
  var h='<div class="permHead"><div class="ph"><b>权限模式</b><span>高能读的节点越多，越能看清设备；只有 Root 才会改动系统设置</span></div>'""",
"""  var active=['','basic','shizuku','root'][tier()]||'basic';
  var h='<div class="permHead"><div class="ph"><b>权限模式</b><span>三档逐级解锁：基础只能看 · Shizuku 更多权限 · Root 开放全部</span></div>'""")

rep("""  h+='<div class="wrap"><div class="card tight" style="display:flex;gap:9px;align-items:center"><span class="pill '+(active!=='basic'?'ok':'warn')+'"><span class="dot"></span>当前：'+esc(permName(active))+'</span>'
   +'<span style="flex:1"></span><span class="hint">'+(S.autoRefresh?'自动刷新开':'自动刷新已暂停')+'</span></div>';""",
"""  h+='<div class="wrap"><div class="card tight" style="display:flex;gap:9px;align-items:center"><span class="pill '+esc(tierObj(tier()).c)+'"><span class="dot"></span>生效：'+esc(permName(active))+'</span>'
   +'<span style="flex:1"></span><span class="hint">'+(S.tierCap==='auto'?'自动跟随授权':'手动上限 '+esc(tierName(Number(S.tierCap))))+'</span></div>'
   +'<div class="btnRow"><button class="btn '+(S.tierCap==='auto'?'pri':'')+'" onclick="tierSet(\\'auto\\')">自动跟随授权状态</button>'
   +'<button class="btn" onclick="go(\\'#/tier\\')">能力矩阵 ›</button></div>';""")

rep("""    var m=PERM_MODES[i],on=S.permMode===m.k,real=active===m.k;
    h+='<div class="modeCard '+(on?'on':'')+'" onclick="permPick(\\''+m.k+'\\')">'""",
"""    var m=PERM_MODES[i],on=S.permMode===m.k,real=active===m.k,unlocked=(i+1)<=tier();
    h+='<div class="modeCard '+(on?'on':'')+'" onclick="permPick(\\''+m.k+'\\')">'""")
rep("""    h+='</ul><span class="mcTag">'+esc(m.tag)+(real?' · 已生效':'')+'</span></div>';""",
"""    h+='</ul><span class="mcTag">'+esc(m.tag)+(real?' · 已生效':(unlocked?' · 已解锁':' · 需升级'))+'</span></div>';""")

# ============ 2. 权限档位页 ============
PAGE = r'''
/* ================= v1.7：权限档位（三档能力矩阵） ================= */
var TIER_CAPS=[
  {n:'查看 CPU / GPU / 温度 / 内存 / 电池',t:1,u:'#/home'},
  {n:'节点探测 / 节点读取 / 采集诊断',t:1,u:'#/diag'},
  {n:'历史曲线 / 采集对比 / 报告导出',t:1,u:'#/report'},
  {n:'完整读取 sysfs / proc / dumpsys',t:2,u:'#/probe'},
  {n:'性能配置（刷新率 / 动画 / 省电 / 冻结器）',t:2,u:'#/tweaks'},
  {n:'命令终端（Shizuku 引擎执行）',t:2,u:'#/term'},
  {n:'应用权限 / 签名 / 网络与温控策略',t:2,u:'#/appinfo'},
  {n:'CPU governor / 频率上限写入',t:3,u:'#/tune'},
  {n:'GPU / 温控 sysfs 节点写入',t:3,u:'#/tune'},
  {n:'性能模式 / 场景模式一键切换',t:3,u:'#/scene'},
  {n:'以 Root 引擎执行任意命令',t:3,u:'#/term'}
];
function tierWhy(){
  if(rootOK())return 'Root 已授权（'+(S.root.manager||'su')+'）· 可用最高档';
  if(shizukuOK())return 'Shizuku 已授权且服务运行中 · 可解锁第 2 档';
  return '未检测到 Shizuku / Root 授权 · 停留在基础档';
}
function tierUpgrade(min){
  if(tierCap()<tierReal()){tierSetByNum(min);return;}
  if(min===2)permApplyShizuku();
  else permApplyRoot();
}
function permApplyShizuku(){
  var s=shizukuState();
  if(shizukuOK()){toast('Shizuku 已授权');return;}
  if(!s.installed){toast('未检测到 Shizuku，正在打开下载页');try{TB.openShizukuManager();}catch(e){}return;}
  if(!s.running){toast('Shizuku 服务未启动，正在打开管理器');openShizuku();return;}
  reqShizuku();
}
function permApplyRoot(){
  if(rootOK()){toast('Root 已授权');return;}
  reqRoot();
  openSheet('<h3>请在 Root 管理器里允许</h3><div class="sSub">'+esc(rootHint())+'</div>'
   +'<div class="note warn">'+ic('warn')+'<div>授权弹窗由 Root 管理器显示。若没弹出，请手动打开管理器，在超级用户列表里把「星野调度」设为允许，再回来点「静默重检」。</div></div>'
   +'<div class="btnRow"><button class="btn pri" onclick="closeSheet();openRootManager()">打开管理器</button>'
   +'<button class="btn" onclick="closeSheet();probeRoot()">静默重检</button></div>');
}
function renderTier(){
  var cur=tier(),real=tierReal(),cap=tierCap(),o=tierObj(cur);
  var h=subHead('权限档位','#/me','<button class="btn sm" onclick="permRefresh();renderTier()">刷新状态</button>');
  h+='<div class="wrap"><div class="authHero"><span class="tag">PERMISSION TIER</span>'
   +'<b>'+esc(o.n)+'</b><p>'+esc(tierWhy())+'</p>'
   +'<div class="az"><span>实际授权 '+esc(tierName(real))+'</span><span>上限 '+(S.tierCap==='auto'?'自动跟随':esc(tierName(Number(cap))))+'</span>'
   +'<span>生效档位 '+cur+' / 3</span><span>已解锁 '+TIER_CAPS.filter(function(x){return x.t<=cur;}).length+' 项能力</span></div></div>';
  h+='<div class="card"><h4>切换档位<i></i></h4><div class="btnRow">';
  for(var i=0;i<TIERS.length;i++){
    var T=TIERS[i],dis=T.t>real;
    h+='<button class="btn '+(cur===T.t&&cap!=='auto'?'pri':(cur===T.t?'pri':''))+'" onclick="'+(dis?'tierUpgrade('+T.t+')':'tierSet('+T.t+')')+'">'
     +(dis?'🔒 ':'')+esc(T.n)+'</button>';
  }
  h+='</div><div class="hint" style="margin-top:7px">档位按实际授权自动判定；也可以手动降档限制自己（本地安全开关，不会改变系统权限）。点 🔒 直接去升级。</div>'
   +'<div class="btnRow"><button class="btn '+(cap==='auto'?'pri':'')+'" onclick="tierSet(\'auto\')">自动跟随授权状态</button></div></div>';
  h+='<div class="card"><h4>能力矩阵<i></i><em>'+TIER_CAPS.length+' 项</em></h4>';
  for(var j=0;j<TIER_CAPS.length;j++){
    var c=TIER_CAPS[j],ok=c.t<=cur;
    h+='<div class="diffRow"><b>'+esc(c.n)+'</b><span>'+esc(tierShort(c.t))+'</span>'
     +'<em class="'+(ok?'diffDown':'diffFlat')+'">'+(ok?'✓ 已解锁':'🔒 未解锁')+'</em>'
     +'<span style="cursor:pointer;color:var(--bl)" onclick="go(\''+c.u+'\')">›</span></div>';
  }
  h+='</div>';
  for(var k=0;k<TIERS.length;k++){
    var T2=TIERS[k],isCur=T2.t===cur,unlocked=T2.t<=cur;
    h+='<div class="tierCard '+(isCur?'cur':(unlocked?'':'lock'))+'">'
     +'<div class="tierH"><div class="ti">'+ic(T2.i)+'</div><b>'+esc(T2.n)+'</b>'
     +'<span class="tag2">TIER '+T2.t+'</span><span class="pill '+T2.c+'"><span class="dot"></span>'+(isCur?'当前':(unlocked?'已含':'锁定'))+'</span></div>'
     +'<div class="tierD">'+esc(T2.d)+'</div><ul>';
    for(var z=0;z<T2.li.length;z++)h+='<li'+(unlocked?'':' class="no"')+'>'+esc(T2.li[z])+'</li>';
    h+='</ul><div class="tierFoot"><span class="hint">'+(T2.t===1?'默认 · 无需授权':(T2.t===2?'无需 Root · 推荐':'需 su · 有风险'))+'</span>';
    if(!unlocked)h+='<button class="btn sm" onclick="tierUpgrade('+T2.t+')">去升级</button>';
    else if(!isCur)h+='<button class="btn sm" onclick="tierSet('+T2.t+')">限制到此档</button>';
    h+='</div></div>';
  }
  h+='<div class="card"><h4>如何升档</h4>'
   +kv('基础 → Shizuku','安装 Shizuku 并启动服务（无线调试 / 电脑 ADB / Root 均可），回来点「申请 Shizuku 授权」选「始终允许」。')
   +kv('Shizuku → Root','需要 KernelSU / Magisk / APatch 等 Root 方案，在超级用户列表里允许本应用。')
   +'<div class="btnRow"><button class="btn pri" onclick="permApplyShizuku()">申请 Shizuku 授权</button>'
   +'<button class="btn" onclick="permApplyRoot()">申请 Root 授权</button></div></div>';
  h+='<div class="note warn">'+ic('warn')+'<div>档位只控制本应用的功能解锁，不会提升或改变系统权限。Shizuku 是 ADB / Shell 级权限，写 sysfs 调频节点通常仍需 Root；所有写入都有二次确认，重启后可能失效。</div></div>';
  h+='<div class="btnRow"><button class="btn" onclick="go(\'#/perm\')">权限中心</button>'
   +'<button class="btn" onclick="go(\'#/shizuku\')">Shizuku 明细</button>'
   +'<button class="btn" onclick="go(\'#/home\')">返回概览</button></div></div>';
  $('view').innerHTML=h;
}

'''
rep("/* ================= 启动 ================= */", PAGE + "/* ================= 启动 ================= */")

open(P, "w", encoding="utf-8").write(t)
print("PAGES17 | tier page:", "function renderTier()" in t, "| caps:", "var TIER_CAPS=" in t,
      "| perm linked:", "tierSet(n);" in t, "| matrix:", "能力矩阵" in t)
