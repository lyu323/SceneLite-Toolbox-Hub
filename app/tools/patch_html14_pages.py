#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.4 三个新页：采集诊断、节点读取、历史曲线。"""
P = "assets/index.html"
t = open(P, encoding="utf-8").read()

def rep(a, b, cnt=1, must=True):
    global t
    if must and a not in t:
        raise SystemExit("ANCHOR: " + a[:170].replace("\n", " "))
    t = t.replace(a, b, cnt)

pages = r'''
/* ================= v1.4：采集诊断 ================= */
function diagRerun(k){
  var c=null;
  for(var i=0;i<COLLECT.length;i++)if(COLLECT[i].k===k)c=COLLECT[i];
  if(!c)return;
  toast('正在重跑「'+c.label+'」…');
  var st=Date.now();
  sh(CMD[c.cmd],function(r){
    var out=String(r.out||''),err=String(r.err||'');
    try{c.parse(out);}catch(e){err+=' [parse] '+e;}
    var item={k:c.k,label:c.label,ok:out.length>0,mode:r.mode||'—',code:r.code,
      ms:Date.now()-st,len:out.length,err:err,
      head:out.split('\n').slice(0,3).join(' / ').slice(0,160),out:out};
    S.probeItems=S.probeItems||[];
    var done=false;
    for(var j=0;j<S.probeItems.length;j++)if(S.probeItems[j].k===k){S.probeItems[j]=item;done=true;}
    if(!done)S.probeItems.push(item);
    renderDiag();renderChips();
    toast(item.ok?('「'+c.label+'」已读到 '+item.len+' 字符'):'「'+c.label+'」仍无输出');
  },'auto');
}
function diagExpand(i){
  var it=(S.probeItems||[])[i];if(!it)return;
  openSheet('<h3>'+esc(it.label)+' · 原始输出</h3>'
   +'<div class="sSub">'+esc(it.mode)+' · code '+esc(it.code)+' · '+(it.ms||0)+'ms · '+it.len+' 字符</div>'
   +'<pre class="code" style="max-height:52vh">'+esc(it.out||'（无输出）')+'</pre>'
   +(it.err?'<div class="note warn">'+ic('warn')+'<div>'+esc(it.err.slice(0,600))+'</div></div>':'')
   +'<div class="btnRow"><button class="btn pri" onclick="copyStr('+jsq(it.out||'')+')">复制输出</button>'
   +'<button class="btn" onclick="closeSheet();diagRerun('+jsq(it.k)+')">重跑本段</button>'
   +'<button class="btn" onclick="closeSheet()">关闭</button></div>');
}
function renderDiag(){
  var items=S.probeItems||[],bad=0;
  for(var q=0;q<items.length;q++)if(!items[q].ok)bad++;
  var h=subHead('采集诊断','#/me','<button class="btn sm" onclick="refreshAll(function(){renderDiag()})">全部重跑</button>');
  h+='<div class="wrap"><div class="note">'+ic('info')+'<div>v1.4 把采集拆成 <b>6 条独立短命令</b>并发执行，任一条失败不影响其它。这里能看到每段用的引擎、退出码、耗时、输出长度和原始输出；读不到数据时先看哪一段是 FAIL。</div></div>';
  h+='<div class="card tight">'
   +kv('采集状态',items.length?(items.length+' 段 · '+(items.length-bad)+' 成功 / '+bad+' 失败'):'尚未采集')
   +kv('执行引擎',(items.length&&items[0].mode)||S.engine||'auto')
   +kv('权限',(rootOK()?'Root 已授权':(shizukuOK()?'Shizuku 已授权':'普通权限')))
   +kv('总耗时',(S.collectMs||0)+' ms')
   +kv('上次采集',S.lastCollect?new Date(S.lastCollect).toLocaleTimeString():'—')+'</div>';
  h+='<div class="btnRow"><button class="btn pri" style="flex:1 0 100%" onclick="refreshAll(function(){renderDiag()})">'+ic('refresh','s')+' 重新采集全部</button></div>'
   +'<div class="btnRow"><button class="btn" onclick="copyStr(diagText())">复制诊断</button>'
   +'<button class="btn" onclick="dlSave(\'采集诊断\',diagText(),\'txt\')">导出诊断</button>'
   +'<button class="btn" onclick="go(\'#/node\')">节点读取</button></div>';
  h+='<div class="sec">逐段结果<i></i><em>'+items.length+' 段</em></div>';
  if(!items.length)h+='<div class="empty">'+ic('info')+'<b>还没有采集记录</b><p>点「重新采集全部」开始。</p></div>';
  for(var i=0;i<items.length;i++){
    var it=items[i];
    h+='<div class="diagRow '+(it.ok?'':'bad')+'" onclick="diagExpand('+i+')">'
     +'<div class="diagH"><b>'+esc(it.label)+'</b><span class="st">'+(it.ok?'OK':(it.timeout?'超时':'FAIL'))+'</span></div>'
     +'<div class="diagMeta"><span>引擎 '+esc(it.mode||'—')+'</span><span>code '+esc(it.code)+'</span>'
     +'<span>'+(it.ms||0)+' ms</span><span>'+it.len+' 字符</span></div>'
     +(it.head?'<div class="diagPre">'+esc(it.head)+'</div>':'')
     +(it.err?'<div class="hint" style="margin-top:6px;color:var(--or)">'+esc(it.err.slice(0,120))+'</div>':'')
     +'</div>';
  }
  h+='<div class="sec">解析后的结果<i></i></div><div class="card">'
   +kv('平台',S.vendor+' · '+S.soc)
   +kv('CPU',S.cpu.policies.length+' 组策略 / '+S.cores.length+' 核 / 平均 '+mhz(S.cpu.avgFreq)+' MHz')
   +kv('GPU',gpuVal()+' MHz · '+esc(S.gpu.path||'无路径'))
   +kv('电池',batLvStr()+' · '+batTempStr()+' · '+esc(S.bat.src||'无来源'))
   +kv('温度',tempStr()+' · '+S.thermal.length+' 个热区')
   +kv('内存',memUsedStr()+' / '+memTotalStr())+'</div>';
  h+='<div class="note warn">'+ic('warn')+'<div>若某段 FAIL 且引擎是 root：说明 su -c 执行该段报错。把「复制诊断」内容发给开发者即可定位；不要改动系统设置。GPU 段即使 OK 也可能所有候选都是 NO，这代表该内核没向 shell 暴露频率节点，此时显示「—」是正确的。</div></div>';
  h+='<div class="btnRow"><button class="btn" onclick="go(\'#/probe\')">节点探测</button>'
   +'<button class="btn" onclick="go(\'#/freqs\')">全核频率</button>'
   +'<button class="btn" onclick="go(\'#/home\')">返回概览</button></div></div>';
  $('view').innerHTML=h;
  if(!items.length)setTimeout(function(){refreshAll(function(){if(path()==='diag')renderDiag();});},120);
}

/* ================= v1.4：节点读取 ================= */
var NODE_PRESETS=[
  ['GPU · GED','/sys/class/devfreq/ged/cur_freq'],
  ['GPU · KGSL','/sys/class/kgsl/kgsl-3d0/devfreq/cur_freq'],
  ['GPU · MTK','/proc/gpufreq/gpufreq_freq'],
  ['GPU 上限','/sys/class/devfreq/ged/max_freq'],
  ['电池电量','/sys/class/power_supply/battery/capacity'],
  ['电池温度','/sys/class/power_supply/battery/temp'],
  ['电池电压','/sys/class/power_supply/battery/voltage_now'],
  ['CPU0 频率','/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq'],
  ['温度 zone0','/sys/class/thermal/thermal_zone0/temp'],
  ['内存','/proc/meminfo']
];
function nodeReadPreset(p){
  var el=$('nodePath');if(el){el.value=p;nodeRead();}
}
function nodeSafe(p){
  return /^\/(sys|proc|dev)\//.test(p)&&!/[;&|`$><\n\r'"\\]/.test(p)&&p.length<220;
}
function nodeRead(){
  var raw=$('nodePath')?$('nodePath').value.trim():'';
  if(!raw){toast('请先填入一个节点路径');return;}
  var paths=raw.split(/[\s,]+/).filter(function(x){return x.length>0;});
  var bad=[],ok=[];
  for(var i=0;i<paths.length;i++){
    if(nodeSafe(paths[i]))ok.push(paths[i]);else bad.push(paths[i]);
  }
  if(!ok.length){toast('路径不合法：只允许 /sys、/proc、/dev 下的路径');return;}
  if(bad.length)toast('已跳过 '+(bad.length)+' 个不合法路径');
  var quoted=[];
  for(var q=0;q<ok.length;q++)quoted.push('"'+ok[q]+'"');
  // 无嵌套引号：先赋给 v 再 echo
  var cmd='for f in '+quoted.join(' ')+'; do\n'
    +'  if [ -f "$f" ]; then\n'
    +'    v=$(cat "$f" 2>/dev/null | head -3)\n'
    +'    echo "NODE=$f|OK|$v"\n'
    +'  elif [ -d "$f" ]; then\n'
    +'    v=$(ls -1 "$f" 2>/dev/null | head -12)\n'
    +'    echo "NODE=$f|DIR|$v"\n'
    +'  else\n'
    +'    echo "NODE=$f|MISS|"\n'
    +'  fi\n'
    +'done';
  S.readPath=raw;
  sh(cmd,function(r){
    var out=String(r.out||'')+(r.err?'\n[stderr] '+r.err:'');
    S.readResult=out;
    if(path()==='node')renderNode();
    toast(out.indexOf('|OK|')>=0||out.indexOf('|DIR|')>=0?'读取完成':'路径都没有返回内容，试试节点探测页');
  },'auto');
}
function nodeRows(){
  var out=S.readResult||'';
  var lines=out.split('\n'),h='',n=0;
  var re=/^NODE=([^|]*)\|(OK|DIR|MISS)\|(.*)$/;
  for(var i=0;i<lines.length;i++){
    var m=re.exec(lines[i].trim());if(!m)continue;
    var p=m[1],st=m[2],v=m[3].replace(/\\n/g,' ').trim();
    h+='<div class="propRow"><div class="probePath" style="flex:1">'+esc(p)+'</div>'
     +'<div class="'+(st==='MISS'?'probeNo':'probeOk')+'" style="font-size:10px;max-width:52%;text-align:right;word-break:break-all">'
     +(st==='MISS'?'不存在':(st==='DIR'?'目录：':'')+esc(v.slice(0,120)||'(空)'))+'</div></div>';
    n++;
  }
  if(!n)return '<div class="hint" style="padding:8px">填路径后点「读取」，结果会显示在这里。<br>支持一次填多个（空格或换行分隔）。</div>';
  return h;
}
function renderNode(){
  var h=subHead('节点读取','#/me','<button class="btn sm" onclick="nodeRead()">读取</button>');
  h+='<div class="wrap"><div class="note">'+ic('info')+'<div>直接读任意 <b>/sys、/proc、/dev</b> 下的节点值。GPU/电池/温度读不到时，用这页手动试路径，比反复改版本快得多。只读，不写入。</div></div>';
  h+='<div class="card"><h4>路径</h4>'
   +'<textarea class="in" id="nodePath" rows="3" placeholder="例如 /sys/class/devfreq/ged/cur_freq" style="width:100%;resize:vertical;font:11px/1.6 ui-monospace,Menlo,monospace">'+esc(S.readPath||'')+'</textarea>'
   +'<div class="nodeChips">';
  for(var i=0;i<NODE_PRESETS.length;i++){
    h+='<span onclick="nodeReadPreset('+jsq(NODE_PRESETS[i][1])+')">'+esc(NODE_PRESETS[i][0])+'</span>';
  }
  h+='</div><div class="btnRow"><button class="btn pri" onclick="nodeRead()">'+ic('terminal','s')+' 读取节点</button>'
   +'<button class="btn" onclick="try{var e=$(\'nodePath\');if(e)e.value=\'\';}catch(e){}">清空</button>'
   +'<button class="btn" onclick="go(\'#/diag\')">采集诊断</button></div></div>';
  h+='<div class="sec">读取结果<i></i><em>'+((S.readResult||'').length)+' 字符</em></div>'
   +'<div class="card" style="padding:6px 12px">'+nodeRows()+'</div>';
  if(S.readResult){
    h+='<div class="btnRow"><button class="btn" onclick="copyStr('+jsq(S.readResult)+')">复制原始输出</button>'
     +'<button class="btn" onclick="dlSave(\'节点读取\',S.readResult,\'txt\')">导出</button></div>'
     +'<pre class="jsonPre" style="max-height:260px">'+esc(S.readResult.slice(0,9000))+'</pre>';
  }
  h+='<div class="note warn">'+ic('warn')+'<div>只允许 /sys、/proc、/dev 下的只读路径，包含 <code>; | &amp; $ ` </code> 等字符的输入会被拒绝。部分节点需要 Root 才能读到；普通权限下返回「不存在」不代表节点一定不存在。</div></div>';
  h+='<div class="btnRow"><button class="btn" onclick="go(\'#/probe\')">节点探测</button>'
   +'<button class="btn" onclick="go(\'#/term\')">命令终端</button>'
   +'<button class="btn" onclick="go(\'#/home\')">返回概览</button></div></div>';
  $('view').innerHTML=h;
}

/* ================= v1.4：历史曲线 ================= */
function histLine(key,maxv,color){
  var a=S.freqHist||[];if(a.length<2)return '';
  var pts=[];
  for(var i=0;i<a.length;i++){
    var v=num(a[i][key]),x=i/(a.length-1)*320;
    var y=112-Math.min(1,v/(maxv||1))*104;
    pts.push(x.toFixed(1)+','+y.toFixed(1));
  }
  return '<polyline points="'+pts.join(' ')+'" fill="none" stroke="'+color+'" stroke-width="2"/>';
}
function histSample(){
  refreshAll(function(){
    if(path()==='history')renderHistory();
    toast('已采样 · 共 '+(S.freqHist||[]).length+' 点');
  });
}
function histToggle(){
  if(S.histLive){S.histLive=false;if(S.histTimer){clearInterval(S.histTimer);S.histTimer=null;}toast('自动采样已停止');}
  else{S.histLive=true;histSample();S.histTimer=setInterval(histSample,5000);toast('自动采样已启动 · 每 5s');}
  renderHistory();
}
function histClear(){S.freqHist=[];renderHistory();toast('历史已清空');}
function histCsv(){
  var a=['时间,CPU(MHz),GPU(MHz),最高温(°C),电量(%)'];
  var h=S.freqHist||[];
  for(var i=0;i<h.length;i++)a.push(new Date(h[i].t).toLocaleTimeString()+','+(h[i].cpu||0)+','+(h[i].gpu||0)+','+(h[i].temp||0)+','+(h[i].bat||0));
  return a.join('\n');
}
function renderHistory(){
  var h=S.freqHist||[];
  var head=subHead('历史曲线','#/me','<button class="btn sm" onclick="histSample()">采样</button>');
  var s='<div class="wrap"><div class="note">'+ic('info')+'<div>每次采集记录 CPU 平均频率、GPU 频率、最高温度、电量，最多保留 40 个点。打开自动采样可看负载变化趋势。</div></div>';
  s+='<div class="card"><div class="btnRow">'
   +'<button class="btn '+(S.histLive?'dan':'pri')+'" style="flex:1 0 100%" onclick="histToggle()">'
   +'<span class="liveDot '+(S.histLive?'on':'')+'"></span>'+(S.histLive?'停止自动采样':'开始自动采样（5s）')+'</button></div>'
   +'<div class="btnRow"><button class="btn" onclick="histSample()">采样一次</button>'
   +'<button class="btn" onclick="histClear()">清空</button>'
   +'<button class="btn" onclick="dlSave(\'历史曲线CSV\',histCsv(),\'csv\')">导出 CSV</button></div></div>';
  s+='<div class="card"><h4>趋势</h4><div class="chart" style="box-shadow:none;border:0;padding:0">'
   +'<svg viewBox="0 0 320 112" preserveAspectRatio="none" style="height:150px">'
   +'<line x1="0" y1="28" x2="320" y2="28" stroke="rgba(255,255,255,.07)"/><line x1="0" y1="56" x2="320" y2="56" stroke="rgba(255,255,255,.07)"/><line x1="0" y1="84" x2="320" y2="84" stroke="rgba(255,255,255,.07)"/>'
   +histLine('cpu',3500,'#6fa8ff')+histLine('gpu',1200,'#a58bff')
   +histLine('temp',60,'#ffb547')+histLine('bat',100,'#4cebd0')
   +(h.length<2?'<text x="160" y="60" text-anchor="middle" fill="var(--dim)" font-size="10">采样 2 次后显示曲线</text>':'')
   +'</svg><div class="histLegend">'
   +'<span><i style="background:#6fa8ff"></i>CPU MHz</span><span><i style="background:#a58bff"></i>GPU MHz</span>'
   +'<span><i style="background:#ffb547"></i>温度 °C</span><span><i style="background:#4cebd0"></i>电量 %</span></div></div></div>';
  s+='<div class="card tight">'+kv('采样点数',h.length+' / 40')
   +kv('自动采样',S.histLive?'进行中 · 每 5s':'已停止')
   +kv('最新 CPU',h.length?(h[h.length-1].cpu||0)+' MHz':'—')
   +kv('最新 GPU',h.length?(h[h.length-1].gpu||0)+' MHz':'—')
   +kv('最新温度',h.length?(h[h.length-1].temp||0)+' °C':'—')
   +kv('最新电量',h.length?(h[h.length-1].bat||0)+' %':'—')+'</div>';
  if(h.length){
    s+='<div class="sec">最近记录<i></i><em>'+h.length+' 条</em></div><div class="card" style="padding:6px 12px">';
    for(var i=h.length-1;i>=Math.max(0,h.length-12);i--){
      s+='<div class="propRow"><div class="pk">'+new Date(h[i].t).toLocaleTimeString()+'</div>'
       +'<div class="pv">CPU '+(h[i].cpu||0)+' · GPU '+(h[i].gpu||0)+' · '+(h[i].temp||0)+'°C · '+(h[i].bat||0)+'%</div></div>';
    }
    s+='</div>';
  }
  s+='<div class="note warn">'+ic('warn')+'<div>曲线按各自量程归一化，仅用于看趋势，不代表同一纵轴刻度。读不到的项记为 0，请结合「采集诊断」判断。</div></div>';
  s+='<div class="btnRow"><button class="btn" onclick="go(\'#/freqs\')">全核频率</button>'
   +'<button class="btn" onclick="go(\'#/diag\')">采集诊断</button>'
   +'<button class="btn" onclick="go(\'#/home\')">返回概览</button></div></div>';
  $('view').innerHTML=head+s;
}

'''
rep("/* ================= 启动 ================= */", pages + "/* ================= 启动 ================= */")

# 离开历史页时停止自动采样
rep("""function go(h){if(S.freqLive&&h!=='#/freqs')freqStop(false);location.hash=h;}""",
"""function go(h){
  if(S.freqLive&&h!=='#/freqs')freqStop(false);
  if(S.histLive&&h!=='#/history'){S.histLive=false;if(S.histTimer){clearInterval(S.histTimer);S.histTimer=null;}}
  location.hash=h;
}""")

# 节点探测页的 CPU_NODE 段：新原始输出里是 CORE= 行，改用 S.cores
rep("""  var cnodes=[],re=/^CPU_NODE=(.*)$/gm,m;
  while((m=re.exec(raw))!==null)cnodes.push(m[1]);
  if(cnodes.length){""",
"""  var cnodes=(S.cores||[]).map(function(c){return c.n+'|'+c.cur+'|'+(c.online?'1':'0');});
  if(cnodes.length){""")

# S 增加 histLive / histTimer
rep("""  probeItems:[],lastCollect:0,collectMs:0,readPath:'',readResult:'',""",
"""  probeItems:[],lastCollect:0,collectMs:0,readPath:'',readResult:'',
  histLive:false,histTimer:null,""")

open(P, "w", encoding="utf-8").write(t)
print("PAGES14 PATCHED | diag:", "function renderDiag()" in t,
      "| node:", "function renderNode()" in t,
      "| history:", "function renderHistory()" in t,
      "| nodeSafe:", "function nodeSafe(" in t)
