#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.6 流畅度核心：
1. 高频刷新不再整页 innerHTML 重建，改为就地更新指标卡数值/进度/脚注（保住滚动位置与输入焦点）。
2. 搜索输入防抖 180ms + 渲染后恢复焦点与光标。
3. collectAll 加并发锁与回调队列，杜绝多个定时器叠加产生重复 shell。
4. 采集状态提示、toast 去重、快照记录（供采集对比页）。
5. CSS：等宽数字、content-visibility、简洁模式关闭昂贵动效。
6. Java：命令执行改固定线程池、缩短 shell 超时。
"""
import re

P = "assets/index.html"
t = open(P, encoding="utf-8").read()

def rep(a, b, cnt=1, must=True):
    global t
    if must and a not in t:
        raise SystemExit("ANCHOR: " + a[:190].replace("\n", " "))
    t = t.replace(a, b, cnt)

# ============ 1. metric 增加 data-m 与数值容器 ============
rep("""function metric(icon,label,val,unit,pct,ft){
  return '<div class="metric"><div class="mh">'+ic(icon)+esc(label)+'</div><b>'+esc(val)+'<small>'+esc(unit)+'</small></b>'
   +'<div class="bar"><i style="width:'+Math.max(3,Math.min(100,pct||0))+'%"></i></div><div class="ft">'+esc(ft||'')+'</div></div>';
}""",
"""function metric(icon,label,val,unit,pct,ft){
  return '<div class="metric" data-m="'+esc(icon)+'"><div class="mh">'+ic(icon)+esc(label)+'</div>'
   +'<b><span class="mv">'+esc(val)+'</span><small>'+esc(unit)+'</small></b>'
   +'<div class="bar"><i style="width:'+Math.max(3,Math.min(100,pct||0))+'%"></i></div><div class="ft">'+esc(ft||'')+'</div></div>';
}
/* v1.6：只更新数值，不重建 DOM —— 高频刷新的关键流畅度修复 */
var MF={
  cpu:function(){return [mhz(S.cpu.avgFreq),S.cpu.avgFreq?Math.min(100,S.cpu.avgFreq/3200000*100):8,'策略 '+S.cpu.policies.length+' 组'];},
  gpu:function(){return [gpuVal(),gpuPct(),gpuExtraNote()];},
  thermo:function(){return [tempVal(),tempPct(),tempNote()];},
  memory:function(){return [memUsedStr(),memPct(),memNote()];},
  battery:function(){return [batVal(),batPct(),'温度 '+batTempStr()];},
  clock:function(){return [(S.cpu.online||'—'),50,'CPU 目录 '+(S.cpu.coreCount||S.cores.length||'—')+' 个'];}
};
function patchMetrics(){
  var box=document.getElementById('metricGrid');
  if(!box)return false;
  var nodes=box.querySelectorAll('.metric'),hit=0;
  for(var i=0;i<nodes.length;i++){
    var el=nodes[i],f=MF[el.getAttribute('data-m')];
    if(!f)continue;
    var v=f(),mv=el.querySelector('.mv'),bar=el.querySelector('.bar i'),ft=el.querySelector('.ft');
    if(mv&&String(mv.textContent)!==String(v[0]))mv.textContent=v[0];
    if(bar)bar.style.width=Math.max(3,Math.min(100,v[1]||0))+'%';
    if(ft&&ft.textContent!==String(v[2]||''))ft.textContent=v[2]||'';
    hit++;
  }
  return hit>0;
}
function focusKeep(id,val){
  try{
    var e=document.getElementById(id);
    if(e&&document.activeElement!==e&&S._focusId===id){
      e.focus();var n=String(val==null?e.value:val).length;
      if(e.setSelectionRange)e.setSelectionRange(n,n);
    }
  }catch(err){}
}
var DEBOUNCE={};
function debounce(key,fn,ms){
  S._focusId=document.activeElement?document.activeElement.id:'';
  clearTimeout(DEBOUNCE[key]);
  DEBOUNCE[key]=setTimeout(function(){try{fn();}catch(e){toast('渲染异常：'+e);}},ms||180);
}
function toast(t){
  var e=$('toast');t=String(t==null?'':t);
  if(t===S._lastToast&&Date.now()-(S._toastAt||0)<700)return;
  S._lastToast=t;S._toastAt=Date.now();
  e.textContent=t;e.className='toast on';clearTimeout(TOAST_T);
  TOAST_T=setTimeout(function(){e.className='toast';},2200);
}""")

# 删除旧 toast 定义
rep("""function toast(t){var e=$('toast');e.textContent=t;e.className='toast on';clearTimeout(TOAST_T);TOAST_T=setTimeout(function(){e.className='toast';},2200);}
""", "", 1, False)

# ============ 2. 两个高频页的指标容器加 id ============
rep("""h+='<div class="sec">实时指标<i></i><em><span onclick="refreshAll()" style="color:var(--cy)">刷新 ›</span></em></div><div class="grid">'""",
"""h+='<div class="sec">实时指标<i></i><em><span id="refreshHint" onclick="refreshAll()" style="color:var(--cy)">刷新 ›</span></em></div><div class="grid" id="metricGrid">'""")

# 监控页的指标容器
m = re.search(r"\+metric\('cpu','CPU 平均频率'[^;]*?\+metric\('clock'", t, re.S)
if m:
    seg = m.group(0)
    # 往上找最近的 '<div class="grid'
    start = t.rfind("<div class=\"grid", 0, m.start())
    end = t.find("'>", start)
    if start >= 0 and 'id="metricGrid"' not in t[start:start+80]:
        k = start + len('<div class="grid')
        t = t[:k] + ' id="metricGrid"' + t[k:]

# ============ 3. softRefresh ============
rep("""function renderCurrent(){renderDock();var p=path(),k=p.split('/')[0];""",
"""/* v1.6：高频刷新走局部更新，避免整页重建导致滚动跳动与输入失焦 */
function softRefresh(){
  renderChips();
  var k=path().split('/')[0];
  if(k==='home'||k==='monitor'){
    if(patchMetrics()){
      var miss=[];
      if(!S.gpu.cur)miss.push('GPU');if(!S.cpu.maxTemp)miss.push('温度');
      if(!S.mem.total)miss.push('内存');if(!S.bat.level)miss.push('电池');
      var key=miss.join('/');
      if(S._missKey!==key){S._missKey=key;renderCurrent();return;}
      var tip=$('refreshHint');if(tip)tip.textContent='刷新 ›';
      var chips=document.querySelector('.hero .chips');
      if(chips){
        var want=['CPU 策略 '+S.cpu.policies.length,'最高温 '+tempStr(),(S.fpsNow?S.fpsNow+' FPS':'帧率待采样'),'命令手册 '+CMDBOOK.length+' 条'];
        var cs=chips.querySelectorAll('span');
        for(var i=0;i<cs.length&&i<want.length;i++)if(cs[i].textContent!==want[i])cs[i].textContent=want[i];
      }
      return;
    }
  }
  renderCurrent();
}
function renderCurrent(){renderDock();var p=path(),k=p.split('/')[0];""")

# ============ 4. collectAll 加并发锁 / 状态 / 快照 ============
rep("""function collectAll(cb,opts){
  opts=opts||{};
  var n=COLLECT.length,done=0,finished=false,items=new Array(n);
  var t0=Date.now();""",
"""function collectAll(cb,opts){
  opts=opts||{};
  S.collectQ=S.collectQ||[];
  if(cb)S.collectQ.push(cb);
  if(S.collectBusy){var tip=$('refreshHint');if(tip)tip.textContent='采集中…';return;}
  S.collectBusy=true;
  var tip0=$('refreshHint');if(tip0)tip0.textContent='采集中…';
  var finishAll=function(items){
    S.collectBusy=false;S.collectCount=(S.collectCount||0)+1;
    var q=S.collectQ||[];S.collectQ=[];
    pushSnapshot();
    var tip=$('refreshHint');if(tip)tip.textContent='刷新 ›';
    for(var z=0;z<q.length;z++){try{q[z](items);}catch(e){}}
  };
  var n=COLLECT.length,done=0,finished=false,items=new Array(n);
  var t0=Date.now();""")

rep("""    if(cb)cb(items);
  },opts.timeout||7000);""",
"""    finishAll(items);
  },opts.timeout||7000);""")

rep("""        if(cb)cb(items);
      }
    },'auto');""",
"""        finishAll(items);
      }
    },'auto');""")

# 快照（供采集对比页）
rep("""function saveProbeRaw(items){""",
"""function pushSnapshot(){
  S.snapshots=S.snapshots||[];
  S.snapshots.push({t:Date.now(),cpu:toMhz(S.cpu.avgFreq),gpu:S.gpu.curMhz||0,
    temp:S.cpu.maxTemp||0,bat:S.bat.level||0,mem:S.mem.total?S.mem.used/1048576:0,
    soc:S.soc,engine:(S.probeItems&&S.probeItems[0]&&S.probeItems[0].mode)||'—'});
  if(S.snapshots.length>24)S.snapshots.shift();
  if(!S.diffManual&&S.snapshots.length>1){
    S.diffA=S.snapshots.length-2;S.diffB=S.snapshots.length-1;
  }
}
function saveProbeRaw(items){""")

# ============ 5. 高频调用改走 softRefresh ============
rep("""function refreshAll(cb){
  collectAll(function(){renderCurrent();if(cb)cb();});
}""",
"""function refreshAll(cb){
  collectAll(function(){softRefresh();if(cb)cb();});
}""")
rep("""function refreshMetrics(){
  collectAll(function(){renderCurrent();});
}""",
"""function refreshMetrics(){
  collectAll(function(){softRefresh();});
}""")
rep("""  S.monitor=true;toast('监控已启动，每 2.5 秒采样');
  sampleFps(function(){renderCurrent();});""",
"""  S.monitor=true;toast('监控已启动，每 2.5 秒采样');
  sampleFps(function(){softRefresh();});""")
rep("""    sampleFps(function(){refreshMetrics();if(path()==='monitor')renderMonitor();});""",
"""    sampleFps(function(){refreshMetrics();});""")
rep("""  setTimeout(function(){try{sampleFps(function(){renderCurrent();});}catch(e){}},1500);""",
"""  setTimeout(function(){try{sampleFps(function(){softRefresh();});}catch(e){}},1500);""")

# ============ 6. 搜索防抖 ============
rep("""oninput="S.ecoQuery=this.value;renderEcosystem()" """.rstrip(),
    """oninput="S.ecoQuery=this.value;debounce(\'eco\',renderEcosystem)" """.rstrip())
rep("""oninput="S.coreQuery=this.value;renderUpstream()" """.rstrip(),
    """oninput="S.coreQuery=this.value;debounce(\'core\',renderUpstream)" """.rstrip())
# 渲染后恢复焦点
rep("""  $('view').innerHTML=h;
}

/* ================= v1.5：上游核心源码 ================= */""",
"""  $('view').innerHTML=h;focusKeep('ecoQ',S.ecoQuery);
}

/* ================= v1.5：上游核心源码 ================= */""")
rep("""  $('view').innerHTML=h;
}

/* ================= 启动 ================= */""",
"""  $('view').innerHTML=h;focusKeep('coreQ',S.coreQuery);
}

/* ================= 启动 ================= */""")

# ============ 7. 简洁模式 / 低负载模式应用 ============
rep("""function applyTheme(){
  try{document.body.setAttribute('data-theme',S.theme||'dark');document.body.setAttribute('data-font',S.font||'normal');}catch(e){}
}""",
"""function applyTheme(){
  try{
    document.body.setAttribute('data-theme',S.theme||'dark');
    document.body.setAttribute('data-font',S.font||'normal');
    document.body.setAttribute('data-perf',S.lite?'lite':'full');
  }catch(e){}
}""")

# ============ 8. 状态字段 ============
rep("""  histLive:false,histTimer:null,sys:{},ecoQuery:'',coreQuery:'',""",
"""  histLive:false,histTimer:null,sys:{},ecoQuery:'',coreQuery:'',
  collectBusy:false,collectQ:[],collectCount:0,snapshots:[],lite:false,lowPower:false,
  nodeFavs:[],diffA:-1,diffB:-1,""")

# ============ 9. CSS ============
css = r'''
/* ===== v1.6：流畅度 ===== */
.metric b,.kv b,.coreFile,.diagMeta span,.tweakVal{font-variant-numeric:tabular-nums}
.metric,.ecoRow,.diagRow,.coreFile{contain:content}
.card,.note,.grid,.coreGrp{content-visibility:auto;contain-intrinsic-size:auto 160px}
.toast,.sheet{will-change:transform,opacity}
body[data-perf="lite"] *{transition:none!important;animation:none!important}
body[data-perf="lite"] .card,body[data-perf="lite"] .metric,body[data-perf="lite"] .hero,
body[data-perf="lite"] .dock,body[data-perf="lite"] .sheet{box-shadow:none!important}
body[data-perf="lite"] body,#view{background-image:none}
.hint.blink{color:var(--cy)}
.diffUp{color:var(--or)}.diffDown{color:var(--cy)}.diffFlat{color:var(--mut)}
.diffRow{display:flex;align-items:center;gap:8px;padding:8px 0;border-bottom:1px dashed rgba(255,255,255,.07);font-size:11.5px}
.diffRow b{flex:1;color:var(--txt);font-weight:650}
.diffRow span{color:var(--mut);font-size:10.5px}
.diffRow em{font-style:normal;font-weight:750;min-width:74px;text-align:right}
'''
rep("</style>", css + "\n</style>")

open(P, "w", encoding="utf-8").write(t)
print("PERF16 | metric data-m:", 'data-m="' in t, "| softRefresh:", "function softRefresh()" in t,
      "| lock:", "S.collectBusy" in t, "| debounce:", "function debounce(" in t,
      "| metricGrid count:", t.count('id="metricGrid"'), "| old toast gone:", "function toast(t){var e=" not in t)
