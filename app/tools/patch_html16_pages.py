#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.6 新功能：体验设置（流畅度开关）、采集对比（快照 diff）、节点收藏；
并补齐版本、路由、入口、快捷计数与文案细节。"""
import re

P = "assets/index.html"
t = open(P, encoding="utf-8").read()

def rep(a, b, cnt=1, must=True):
    global t
    if must and a not in t:
        raise SystemExit("ANCHOR: " + a[:190].replace("\n", " "))
    t = t.replace(a, b, cnt)

# ================= 版本与文案 =================
rep("SCENE LITE · v1.5.0", "SCENE LITE · v1.6.0")
rep("v1.5.0 · 独立实现的性能调度工具", "v1.6.0 · 独立实现的性能调度工具")
rep("版本：1.5.0", "版本：1.6.0")
rep("'版本','1.5.0 (6)'", "'版本','1.6.0 (7)'")
rep("<h4>v1.5.0 更新</h4>", "<h4>v1.6.0 更新</h4>")
rep("<h4>v1.5.0 之前的更新</h4>", "<h4>v1.5.0 及更早</h4>")
rep("""  h+='<div class="card"><h4>v1.6.0 更新</h4><p>· 整合 GitHub""",
"""  h+='<div class="card"><h4>v1.6.0 更新</h4><p>· 流畅度重做：高频刷新不再整页重建，改为就地更新指标卡数值/进度/脚注，滚动位置与输入焦点不再丢失；搜索输入防抖并自动恢复光标<br>· 采集加并发锁与回调队列，杜绝定时器叠加导致重复 shell；命令执行改固定线程池、缩短卡住命令的等待<br>· 新增「体验设置」：简洁模式（关闭动效与阴影）、低负载模式（自动采样降频）、采样间隔、数据清理与采集状态统计<br>· 新增「采集对比」：自动记录最多 24 次采集快照，任选两次对比 CPU / GPU / 温度 / 电量 / 内存变化，可导出<br>· 节点读取支持常用路径收藏（本地持久化）；顶栏采集中提示、toast 去重、数字等宽、长列表按需渲染<br>· 细节：监控页每 2.5 秒不再整页重绘、状态条与引导文案随数据局部更新、7 段采集文案修正</p></div>';
  h+='<div class="card"><h4>v1.6.0 之前的更新</h4><p>· 整合 GitHub""")

rep("['check','采集诊断','6 段命令状态 / 引擎 / 耗时 / 原始输出','#/diag']",
    "['check','采集诊断','7 段命令状态 / 引擎 / 耗时 / 原始输出','#/diag']")

# ================= 路由 / 归类 / 入口 =================
rep("""  else if(k==='upstream')renderUpstream();
  else renderHome();""",
"""  else if(k==='upstream')renderUpstream();
  else if(k==='perf')renderPerf();
  else if(k==='diff')renderDiff();
  else renderHome();""")
rep("""      'diag','node','history','tweaks','ecosystem','upstream'].indexOf(root)>=0&&t.k==='me'""",
"""      'diag','node','history','tweaks','ecosystem','upstream','perf','diff'].indexOf(root)>=0&&t.k==='me'""")
rep("""  var items=[
    ['bolt','性能配置','刷新率 / 动画 / 省电 / 性能模式 · Shizuku 可调','#/tweaks'],""",
"""  var items=[
    ['settings','体验设置','简洁 / 低负载模式、采样间隔与数据管理','#/perf'],
    ['chart','采集对比','两次采集快照的指标变化与导出','#/diff'],
    ['bolt','性能配置','刷新率 / 动画 / 省电 / 性能模式 · Shizuku 可调','#/tweaks'],""")
rep("""   +quick('terminal','上游核心','#/upstream')
   +'</div>';""",
"""   +quick('terminal','上游核心','#/upstream')
   +quick('settings','体验设置','#/perf')
   +quick('chart','采集对比','#/diff')
   +'</div>';""")
rep("""  h+='<div class="sec">快捷入口<i></i><em>18 项</em></div><div class="grid g3">'""",
"""  h+='<div class="sec">快捷入口<i></i><em>20 项</em></div><div class="grid g3">'""")

# ================= 低负载模式落地 =================
rep("""  },2500);
  renderCurrent();""",
"""  },S.lowPower?5000:2500);
  renderCurrent();""")
rep("""  else{S.histLive=true;histSample();S.histTimer=setInterval(histSample,5000);toast('自动采样已启动 · 每 5s');}""",
"""  else{S.histLive=true;histSample();var hi=S.lowPower?10000:5000;S.histTimer=setInterval(histSample,hi);toast('自动采样已启动 · 每 '+(hi/1000)+'s');}""")
rep("""  collectAll(function(){
    if(path()==='freqs')renderFreqs();
    else renderCurrent();
  });""",
"""  collectAll(function(){
    if(path()==='freqs')renderFreqs();
    else softRefresh();
  });""")

# ================= 节点收藏 =================
rep("""  h+='</div><div class="perfGrid"><button class="btn pri" onclick="nodeRead()">'+ic('terminal','s')+' 读取节点</button>'""",
"""  h+='</div>';
  var favs=S.nodeFavs||[];
  h+='<div class="sec" style="margin:10px 0 2px">我的收藏<i></i><em>'+favs.length+' 条</em></div><div class="nodeChips">';
  if(!favs.length)h+='<span style="background:rgba(255,255,255,.05);color:var(--mut);cursor:default">暂无收藏，点「收藏当前路径」添加</span>';
  for(var fi=0;fi<favs.length;fi++){
    h+='<span onclick="nodeReadPreset('+jsq(favs[fi])+')" title="'+esc(favs[fi])+'">★ '+esc(favs[fi].split('/').slice(-2).join('/'))+'</span>';
  }
  h+='</div><div class="perfGrid"><button class="btn pri" onclick="nodeRead()">'+ic('terminal','s')+' 读取节点</button>'
   +'<button class="btn" onclick="nodeFavAdd()">收藏当前路径</button>'
   +'<button class="btn" onclick="nodeFavClear()">清空收藏</button>'""")


# ================= 两个新页 =================
pages = r'''

function nodeFavAdd(){
  var raw=$('nodePath')?$('nodePath').value.trim():'';
  if(!raw){toast('请先填入路径');return;}
  var ps=raw.split(/[\s,]+/).filter(function(x){return nodeSafe(x);});
  if(!ps.length){toast('路径不合法，未收藏');return;}
  S.nodeFavs=S.nodeFavs||[];
  var add=0;
  for(var i=0;i<ps.length;i++){
    if(S.nodeFavs.indexOf(ps[i])<0){S.nodeFavs.push(ps[i]);add++;}
  }
  if(S.nodeFavs.length>24)S.nodeFavs=S.nodeFavs.slice(-24);
  try{localStorage.setItem('scenelite_nodefavs',JSON.stringify(S.nodeFavs));}catch(e){}
  renderNode();toast(add?('已收藏 '+add+' 个路径'):'这些路径已在收藏里');
}
function nodeFavClear(){
  S.nodeFavs=[];
  try{localStorage.setItem('scenelite_nodefavs','[]');}catch(e){}
  renderNode();toast('收藏已清空');
}

/* ================= v1.6：体验设置 ================= */
function perfSave(){
  try{
    localStorage.setItem('scenelite_lite',S.lite?'1':'0');
    localStorage.setItem('scenelite_lowpower',S.lowPower?'1':'0');
  }catch(e){}
  applyTheme();
}
function perfLite(){
  S.lite=!S.lite;perfSave();renderPerf();
  toast(S.lite?'简洁模式已开启 · 动效与阴影已关闭':'已恢复完整动效');
}
function perfLow(){
  S.lowPower=!S.lowPower;perfSave();
  if(S.histLive){clearInterval(S.histTimer);S.histTimer=setInterval(histSample,S.lowPower?10000:5000);}
  if(S.monitor){clearInterval(S.monitorTimer);
    S.monitorTimer=setInterval(function(){sampleFps(function(){refreshMetrics();});},S.lowPower?5000:2500);}
  renderPerf();
  toast(S.lowPower?'低负载模式已开启 · 自动采样降频':'已恢复正常采样频率');
}
function perfInterval(ms){freqSetInterval(ms);renderPerf();}
function perfClear(kind){
  if(kind==='hist'){S.freqHist=[];toast('历史曲线已清空');}
  else if(kind==='snap'){S.snapshots=[];S.diffA=-1;S.diffB=-1;toast('采集快照已清空');}
  else if(kind==='logs'){LOGS.length=0;toast('命令日志已清空');}
  else if(kind==='fav'){nodeFavClear();return;}
  renderPerf();
}
function renderPerf(){
  var items=S.probeItems||[];
  var h=subHead('体验设置','#/me','<button class="btn sm" onclick="refreshAll(function(){renderPerf()})">刷新</button>');
  h+='<div class="wrap"><div class="note">'+ic('info')+'<div>为低端机或省电场景准备：关掉不必要的动效与自动采样，保留全部功能。设置只存在本机，重启 App 后仍生效。</div></div>';
  h+='<div class="card"><h4>渲染与动效</h4>'
   +'<div class="btnRow"><button class="btn '+(S.lite?'pri':'')+'" style="flex:1 0 100%" onclick="perfLite()">'+(S.lite?'● 简洁模式 · 已开启':'○ 简洁模式 · 关闭')+'</button></div>'
   +'<div class="hint" style="margin:4px 0 10px">关闭过渡动画、阴影与背景渐变，减少 WebView 重绘；数字统一等宽，不再左右跳动。</div>'
   +'<div class="btnRow"><button class="btn" onclick="fontSet(\'normal\')">标准字号</button>'
   +'<button class="btn" onclick="fontSet(\'large\')">大字号</button>'
   +'<button class="btn" onclick="themeSet(\'dark\')">深色</button>'
   +'<button class="btn" onclick="themeSet(\'night\')">纯黑</button>'
   +'<button class="btn" onclick="themeSet(\'light\')">浅色</button></div></div>';
  h+='<div class="card"><h4>采集与刷新</h4>'
   +'<div class="btnRow"><button class="btn '+(S.lowPower?'pri':'')+'" style="flex:1 0 100%" onclick="perfLow()">'+(S.lowPower?'● 低负载模式 · 已开启':'○ 低负载模式 · 关闭')+'</button></div>'
   +'<div class="hint" style="margin:4px 0 10px">监控自动采样 2.5s→5s，历史曲线 5s→10s；不影响手动刷新与全部功能。</div>'
   +'<div class="sec" style="margin:8px 0 4px">实时频率采样间隔<i></i></div><div class="btnRow">'
   +[1500,2500,5000].map(function(ms){
      return '<button class="btn '+(S.freqInterval===ms?'pri':'')+'" onclick="perfInterval('+ms+')">'+(ms/1000)+'s</button>';
    }).join('')
   +'</div></div>';
  h+='<div class="card"><h4>运行状态</h4>'
   +kv('累计采集轮次',(S.collectCount||0)+' 轮')
   +kv('当前状态',S.collectBusy?'采集中…':'空闲')
   +kv('最近一轮耗时',(S.collectMs||0)+' ms')
   +kv('采集段数',COLLECT.length+' 段 · '+(items.length?items.filter(function(x){return x.ok;}).length+' 段成功':'尚未采集'))
   +kv('快照 / 历史点',(S.snapshots||[]).length+' / '+(S.freqHist||[]).length)
   +kv('命令日志 / 收藏',LOGS.length+' / '+(S.nodeFavs||[]).length)+'</div>';
  h+='<div class="card"><h4>数据管理</h4><div class="btnRow">'
   +'<button class="btn" onclick="perfClear(\'hist\')">清空历史曲线</button>'
   +'<button class="btn" onclick="perfClear(\'snap\')">清空采集快照</button>'
   +'<button class="btn" onclick="perfClear(\'logs\')">清空命令日志</button>'
   +'<button class="btn" onclick="perfClear(\'fav\')">清空节点收藏</button></div>'
   +'<div class="hint" style="margin-top:8px">只清本机缓存与记录，不改系统设置，不卸载应用。</div></div>';
  h+='<div class="note warn">'+ic('warn')+'<div>如果开启简洁模式后觉得界面太"硬"，随时回来关掉即可；主题与字号也可在「我的 → 外观」里单独调整。</div></div>';
  h+='<div class="btnRow"><button class="btn" onclick="go(\'#/diff\')">采集对比</button>'
   +'<button class="btn" onclick="go(\'#/diag\')">采集诊断</button>'
   +'<button class="btn" onclick="go(\'#/home\')">返回概览</button></div></div>';
  $('view').innerHTML=h;
}

/* ================= v1.6：采集对比 ================= */
var DIFF_FIELDS=[
  {k:'cpu',n:'CPU 平均频率',u:'MHz',d:0},
  {k:'gpu',n:'GPU 频率',u:'MHz',d:0},
  {k:'temp',n:'最高温度',u:'°C',d:1},
  {k:'bat',n:'电池电量',u:'%',d:0},
  {k:'mem',n:'内存已用',u:'MB',d:0}
];
function diffText(){
  var s=S.snapshots||[],a=s[S.diffA],b=s[S.diffB];
  var out=['星野调度 · 采集对比',nowStr(),''];
  if(!a||!b){out.push('快照不足，请先采样两次。');return out.join('\n');}
  out.push('基准：'+new Date(a.t).toLocaleString()+' · '+a.soc);
  out.push('对比：'+new Date(b.t).toLocaleString()+' · '+b.soc);
  out.push('间隔：'+((b.t-a.t)/1000).toFixed(1)+' s');out.push('');
  for(var i=0;i<DIFF_FIELDS.length;i++){
    var f=DIFF_FIELDS[i],d=(b[f.k]||0)-(a[f.k]||0);
    out.push(f.n+'：'+fmtN(a[f.k],f.d)+' → '+fmtN(b[f.k],f.d)+' '+f.u+'  （'+(d>0?'+':'')+fmtN(d,f.d)+'）');
  }
  return out.join('\n');
}
function fmtN(v,d){v=Number(v||0);return d?v.toFixed(1):Math.round(v);}
function diffPick(i){if(i<0)return;var s=S.snapshots||[];if(!s.length)return;
  if(S.diffA<0||S.diffB<0){S.diffA=Math.max(0,s.length-2);S.diffB=s.length-1;}
  renderDiff();}
function diffSet(which,i){
  S.diffManual=true;
  if(which==='a')S.diffA=Number(i);else S.diffB=Number(i);
  renderDiff();
}
function diffNow(){
  S.diffManual=false;pushSnapshot();
  S.diffA=(S.snapshots||[]).length-2;S.diffB=(S.snapshots||[]).length-1;
  renderDiff();toast('已记录当前快照');
}
function renderDiff(){
  var s=S.snapshots||[],n=s.length;
  if(!S.diffManual||S.diffA<0||S.diffB<0||S.diffA>=n||S.diffB>=n){
    S.diffA=n>1?n-2:-1;S.diffB=n>1?n-1:-1;
  }
  var a=s[S.diffA],b=s[S.diffB];
  var h=subHead('采集对比','#/me','<button class="btn sm" onclick="diffNow()">记快照</button>');
  h+='<div class="wrap"><div class="note">'+ic('info')+'<div>每次采集自动记录一份快照（最多 24 份），任选两次对比指标变化，适合验证「改了设置到底有没有效果」。数据只存本机内存。</div></div>';
  h+='<div class="card"><h4>选择快照<i></i><em>'+n+' 份</em></h4>';
  if(n<2){
    h+='<div class="hint">至少需要 2 份快照。点右上角「记快照」，或点下方「采样一次」。</div>';
  }else{
    h+='<div class="hint" style="margin-bottom:6px">基准</div><select class="in" style="width:100%" onchange="diffSet(\'a\',this.value)">'
     +s.map(function(x,i){return '<option value="'+i+'" '+(i===S.diffA?'selected':'')+'>#'+(i+1)+' · '+new Date(x.t).toLocaleTimeString()+'</option>';}).join('')+'</select>'
     +'<div class="hint" style="margin:8px 0 6px">对比</div><select class="in" style="width:100%" onchange="diffSet(\'b\',this.value)">'
     +s.map(function(x,i){return '<option value="'+i+'" '+(i===S.diffB?'selected':'')+'>#'+(i+1)+' · '+new Date(x.t).toLocaleTimeString()+'</option>';}).join('')+'</select>';
  }
  h+='<div class="btnRow"><button class="btn pri" onclick="refreshAll(function(){if(path()===\'diff\')renderDiff()})">采样一次</button>'
   +'<button class="btn" onclick="diffNow()">记快照</button>'
   +'<button class="btn" onclick="dlSave(\'采集对比\',diffText(),\'txt\')">导出</button></div></div>';
  if(a&&b){
    h+='<div class="card"><h4>指标变化</h4>'
     +kv('时间间隔',((b.t-a.t)/1000).toFixed(1)+' s')
     +kv('平台 / 引擎',a.soc+' · '+b.engine);
    for(var i=0;i<DIFF_FIELDS.length;i++){
      var f=DIFF_FIELDS[i],d=(b[f.k]||0)-(a[f.k]||0),cls=d>0?'diffUp':(d<0?'diffDown':'diffFlat'),arrow=d>0?'↑':(d<0?'↓':'—');
      h+='<div class="diffRow"><b>'+esc(f.n)+'</b><span>'+fmtN(a[f.k],f.d)+' → '+fmtN(b[f.k],f.d)+' '+esc(f.u)+'</span>'
       +'<em class="'+cls+'">'+arrow+' '+Math.abs(fmtN(d,f.d))+'</em></div>';
    }
    h+='</div>';
    h+='<div class="card"><h4>快照清单<i></i><em>'+n+' 条</em></h4></div>';
  }
  h+='<div class="card" style="padding:6px 12px">';
  for(var j=n-1;j>=Math.max(0,n-12);j--){
    var x=s[j];
    h+='<div class="propRow"><div class="pk">#'+(j+1)+' '+new Date(x.t).toLocaleTimeString()+'</div>'
     +'<div class="pv">CPU '+fmtN(x.cpu)+' · GPU '+fmtN(x.gpu)+' · '+fmtN(x.temp,1)+'°C · '+fmtN(x.bat)+'%</div></div>';
  }
  if(!n)h+='<div class="hint" style="padding:8px">还没有快照，点「采样一次」或「记快照」。</div>';
  h+='</div>';
  h+='<div class="note warn">'+ic('warn')+'<div>快照存于内存，退出 App 会清空；需要长期留档请用「导出」或「性能报告」。读不到的指标记为 0，对比前请结合「采集诊断」确认。</div></div>';
  h+='<div class="btnRow"><button class="btn" onclick="copyStr(diffText())">复制对比</button>'
   +'<button class="btn" onclick="go(\'#/history\')">历史曲线</button>'
   +'<button class="btn" onclick="go(\'#/home\')">返回概览</button></div></div>';
  $('view').innerHTML=h;
}

'''
# 去掉模板里对 JS 字符串内引号的多余转义（r-string 内已写 \' 形式，需变成 \' 正常）
pages = pages.replace("\'", "\'")
rep("/* ================= 启动 ================= */", pages + "/* ================= 启动 ================= */")

# ================= boot 读取持久化 =================
rep("""  try{S.font=localStorage.getItem('scenelite_font')||'normal';}catch(e){S.font='normal';}
  applyTheme();""",
"""  try{S.font=localStorage.getItem('scenelite_font')||'normal';}catch(e){S.font='normal';}
  try{S.lite=localStorage.getItem('scenelite_lite')==='1';}catch(e){S.lite=false;}
  try{S.lowPower=localStorage.getItem('scenelite_lowpower')==='1';}catch(e){S.lowPower=false;}
  try{S.nodeFavs=JSON.parse(localStorage.getItem('scenelite_nodefavs')||'[]');}catch(e){S.nodeFavs=[];}
  if(!Array.isArray(S.nodeFavs))S.nodeFavs=[];
  applyTheme();""")

open(P, "w", encoding="utf-8").write(t)
print("PAGES16 | perf:", "function renderPerf()" in t, "| diff:", "function renderDiff()" in t,
      "| fav:", "function nodeFavAdd()" in t, "| routes:", "k==='perf'" in t and "k==='diff'" in t,
      "| version:", "SCENE LITE · v1.6.0" in t)
