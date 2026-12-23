#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.4 采集层重做：
- 把 v1.3 的一条 6KB 复合命令拆成 6 条独立短命令，任一条失败不影响其它。
- 全部消除「echo "  $k=$(cat "$d/$k")"」这类嵌套双引号，避免 su -c 二次解析截断。
- 复杂判断移到前端 JS；每条命令记录状态供「采集诊断」页展示。
真机反馈：KernelSU 下只有 CPU 段成功、GPU/电池/温度/内存全丢，即此因。
"""
import json

P = "assets/index.html"
t = open(P, encoding="utf-8").read()

def rep(a, b, cnt=1, must=True):
    global t
    if must and a not in t:
        raise SystemExit("ANCHOR: " + a[:170].replace("\n", " "))
    t = t.replace(a, b, cnt)

def jsq(s):
    return json.dumps(s, ensure_ascii=False)

SOC = "echo PLATFORM=$(getprop ro.board.platform); echo HARDWARE=$(getprop ro.hardware); echo BOARD=$(getprop ro.product.board); echo MTK=$(getprop ro.mediatek.platform); echo BOOTHW=$(getprop ro.boot.hardware); echo ABI=$(getprop ro.product.cpu.abi); echo REL=$(getprop ro.build.version.release); echo SDK=$(getprop ro.build.version.sdk); echo MODEL=$(getprop ro.product.model); echo BRAND=$(getprop ro.product.manufacturer)"

CPU = "\n".join([
    "echo ===POLICIES===",
    "for p in /sys/devices/system/cpu/cpufreq/policy*; do",
    '  [ -d "$p" ] || continue',
    "  echo POLICY=$p",
    '  echo CORES=$(cat "$p/related_cpus" 2>/dev/null)',
    '  echo CUR=$(cat "$p/scaling_cur_freq" 2>/dev/null)',
    '  echo MIN=$(cat "$p/scaling_min_freq" 2>/dev/null)',
    '  echo MAX=$(cat "$p/scaling_max_freq" 2>/dev/null)',
    '  echo HARDMAX=$(cat "$p/cpuinfo_max_freq" 2>/dev/null)',
    '  echo GOV=$(cat "$p/scaling_governor" 2>/dev/null)',
    '  echo AVGOV=$(cat "$p/scaling_available_governors" 2>/dev/null)',
    '  echo AVGFREQ=$(cat "$p/scaling_available_frequencies" 2>/dev/null)',
    "done",
    "echo ===CORE_LIST===",
    "for c in /sys/devices/system/cpu/cpu[0-9]*; do",
    '  [ -d "$c" ] || continue',
    "  n=$(basename $c)",
    '  cur=$(cat "$c/cpufreq/scaling_cur_freq" 2>/dev/null)',
    '  mn=$(cat "$c/cpufreq/scaling_min_freq" 2>/dev/null)',
    '  mx=$(cat "$c/cpufreq/scaling_max_freq" 2>/dev/null)',
    '  hd=$(cat "$c/cpufreq/cpuinfo_max_freq" 2>/dev/null)',
    '  gv=$(cat "$c/cpufreq/scaling_governor" 2>/dev/null)',
    '  on=1; [ -f "$c/online" ] && on=$(cat "$c/online" 2>/dev/null)',
    '  av=$(cat "$c/cpufreq/scaling_available_frequencies" 2>/dev/null)',
    '  echo CORE=$n|$cur|$mn|$mx|$hd|$gv|$on|$av',
    "done",
    "echo ===ONLINE===",
    "cat /sys/devices/system/cpu/online 2>/dev/null",
    "echo ===CORES===",
    "ls -1 /sys/devices/system/cpu/ 2>/dev/null | grep -E '^cpu[0-9]+$' | wc -l",
])

# 全部无嵌套引号：先赋给 v，再 echo
GPU = "\n".join([
    "echo ===GPU===",
    "echo GPU_PROP_PLATFORM=$(getprop ro.board.platform)",
    "echo GPU_PROP_HARDWARE=$(getprop ro.hardware)",
    "echo GPU_PROP_MTK=$(getprop ro.mediatek.platform)",
    "echo GPU_DEVFREQ_LIST=$(ls /sys/class/devfreq/ 2>/dev/null)",
    "echo GPU_KGSL_LIST=$(ls /sys/class/kgsl/ 2>/dev/null)",
    "echo ===CURCAND===",
    "for f in /sys/class/kgsl/kgsl-3d0/devfreq/cur_freq /sys/class/kgsl/kgsl-3d0/gpuclk /sys/class/devfreq/ged/cur_freq /sys/class/devfreq/gpu/cur_freq /sys/class/devfreq/mali/cur_freq /sys/class/devfreq/g3d/cur_freq /sys/class/devfreq/mali0/cur_freq /proc/gpufreq/gpufreq_freq /sys/kernel/gpufreq/cur_freq /sys/module/ged/parameters/gpu_clock /sys/class/misc/mali0/device/clock; do",
    '  if [ -f "$f" ]; then',
    '    v=$(cat "$f" 2>/dev/null | head -1)',
    '    echo "CURCAND=$f|YES|$v"',
    "  else",
    '    echo "CURCAND=$f|NO|"',
    "  fi",
    "done",
    "echo ===MAXCAND===",
    "for f in /sys/class/kgsl/kgsl-3d0/devfreq/max_freq /sys/class/kgsl/kgsl-3d0/max_gpuclk /sys/class/devfreq/ged/max_freq /sys/class/devfreq/gpu/max_freq /sys/class/devfreq/mali/max_freq /sys/kernel/gpufreq/max_freq; do",
    '  if [ -f "$f" ]; then',
    '    v=$(cat "$f" 2>/dev/null | head -1)',
    '    echo "MAXCAND=$f|YES|$v"',
    "  else",
    '    echo "MAXCAND=$f|NO|"',
    "  fi",
    "done",
    "echo ===AVAIL===",
    "echo GPU_AVAIL_GED=$(cat /sys/class/devfreq/ged/available_frequencies 2>/dev/null)",
    "echo GPU_AVAIL_KGSL=$(cat /sys/class/kgsl/kgsl-3d0/devfreq/available_frequencies 2>/dev/null)",
    "echo GPU_AVAIL_GPU=$(cat /sys/class/devfreq/gpu/available_frequencies 2>/dev/null)",
    "echo ===GPU_END===",
])

BAT = "\n".join([
    "echo ===BAT===",
    "echo BAT_DUMPSYS_BEGIN",
    "dumpsys battery 2>/dev/null | head -30",
    "echo BAT_DUMPSYS_END",
    "echo ===SUPPLY===",
    "for d in /sys/class/power_supply/*; do",
    '  [ -d "$d" ] || continue',
    '  n=$(basename "$d")',
    "  echo SUPPLY=$n",
    "  for k in type present capacity temp temperature voltage_now voltage_avg current_now status health technology charge_full charge_full_design cycle_count; do",
    '    if [ -f "$d/$k" ]; then',
    '      v=$(cat "$d/$k" 2>/dev/null | head -1)',
    '      echo "  $k=$v"',
    "    fi",
    "  done",
    "done",
    "echo ===BAT_END===",
])

THERMAL = "\n".join([
    "echo ===THERMAL===",
    "for z in /sys/class/thermal/thermal_zone*; do",
    '  [ -d "$z" ] || continue',
    '  t=$(cat "$z/type" 2>/dev/null)',
    '  v=$(cat "$z/temp" 2>/dev/null)',
    '  if [ -n "$v" ]; then echo "ZONE=$t|$v|$z"; fi',
    "done",
    "for d in /sys/class/power_supply/*; do",
    '  [ -d "$d" ] || continue',
    "  for k in temp temperature btemp; do",
    '    if [ -f "$d/$k" ]; then',
    '      v=$(cat "$d/$k" 2>/dev/null | head -1)',
    '      echo "BATTEMP=$k|$v|$d/$k"',
    "    fi",
    "  done",
    "done",
    "echo ===THERMAL_END===",
])

MEM = "cat /proc/meminfo | head -8"

# 兼容旧引用：freqAll/probeAll 不再发长命令，仅作为分段标记的常量
FREQ_ALL = "echo SNAPSHOT_UNUSED"
PROBE_ALL = "echo PROBE_UNUSED"

# ================= 替换 CMD 块 =================
i = t.find("var CMD={")
j = t.find("var CMDBOOK=[", i)
if i < 0 or j < 0:
    raise SystemExit("CMD block not found")
new_cmd_lines = [
    "var CMD={",
    "  soc:" + jsq(SOC) + ",",
    "  cpu:" + jsq(CPU) + ",",
    "  gpu:" + jsq(GPU) + ",",
    "  bat:" + jsq(BAT) + ",",
    "  thermal:" + jsq(THERMAL) + ",",
    "  mem:" + jsq(MEM) + ",",
    "  freqAll:" + jsq(FREQ_ALL) + ",",
    "  probeAll:" + jsq(PROBE_ALL) + ",",
    "  fps:\"dumpsys SurfaceFlinger --latency 2>/dev/null | tail -70\",",
    "  gfx:\"dumpsys gfxinfo 2>/dev/null | grep -E 'Total frames|Janky frames|50th percentile|90th percentile|95th percentile|Number Missed Vsync' | head -10\",",
    "  load:\"cat /proc/loadavg 2>/dev/null; echo ===; cat /proc/stat | head -1\",",
    "  nodes:\"ls -la \\\"__PATH__\\\" 2>/dev/null || echo 不可读\",",
    "  props:\"getprop | grep -i -E 'qcom|mediatek|mt[0-9]|sm[0-9]|sdm|exynos|kirin|board.platform|hardware' | head -24\",",
    "  batteryFull:" + jsq("dumpsys battery 2>/dev/null"),
    "};",
]
t = t[:i] + "\n".join(new_cmd_lines) + "\n" + t[j:]

# ================= 重写 parseGpu =================
a = t.find("function parseGpu(")
b = t.find("function parseMem(", a)
if a < 0 or b < 0:
    raise SystemExit("parseGpu block not found")
new_gpu = r'''function parseGpu(txt){
  var s=String(txt||''),o={platform:gpuPlatformName(),cur:0,max:0,min:0,list:[],path:'',kind:'',raw:s,cands:[]};
  var dl=/^GPU_DEVFREQ_LIST=(.*)$/m.exec(s);if(dl)o.devfreqList=dl[1].trim();
  var kl=/^GPU_KGSL_LIST=(.*)$/m.exec(s);if(kl)o.kgslList=kl[1].trim();
  var re=/^(CURCAND|MAXCAND|GPU_CAND)=([^|]*)\|(YES|NO)\|(.*)$/gm,m;
  var curC=[],maxC=[];
  while((m=re.exec(s))!==null){
    var p=m[2],ok=m[3]==='YES',v=m[4];
    var hit=/(\d{5,15})/.exec(v||'');
    var val=hit?num(hit[1]):0;
    if(m[1]==='MAXCAND')maxC.push({p:p,ok:ok,v:val,raw:v});
    else{curC.push({p:p,ok:ok,v:val,raw:v});o.cands.push({p:p,ok:ok,v:v});}
  }
  // 取第一个「存在且读数有效」的候选作为当前频率；判断放前端，shell 只负责 cat
  for(var i=0;i<curC.length;i++){
    if(curC[i].ok&&curC[i].v>0){o.cur=curC[i].v;o.path=curC[i].p;break;}
  }
  for(var j=0;j<maxC.length;j++){
    if(maxC[j].ok&&maxC[j].v>o.max)o.max=maxC[j].v;
  }
  // 兼容 v1.2 / v1.3 旧字段
  if(!o.cur){var m1=/^GPU_CUR=(\d+)/m.exec(s);if(m1)o.cur=num(m1[1]);}
  if(!o.max){var m2=/^GPU_MAX=(\d+)/m.exec(s);if(m2)o.max=num(m2[1]);}
  if(!o.path){var pp=/^GPU_PATH=(.*)$/m.exec(s);if(pp)o.path=pp[1].trim();}
  if(!o.cur){var m3=s.match(/cur_freq=(\d+)/);if(m3)o.cur=num(m3[1]);}
  if(!o.cur){var m4=s.match(/gpuclk=(\d+)/);if(m4)o.cur=num(m4[1]);}
  if(!o.max){var m5=s.match(/max_freq=(\d+)/);if(m5)o.max=num(m5[1]);}
  if(!o.max){var m6=s.match(/max_gpuclk=(\d+)/);if(m6)o.max=num(m6[1]);}
  // 可用频率档位：三处来源合并
  var av=[],ar=/^GPU_AVAIL_\w+=(.*)$/gm,am;
  while((am=ar.exec(s))!==null){
    var parts=am[1].trim().split(/[\s,]+/);
    for(var q=0;q<parts.length;q++)if(/^\d+$/.test(parts[q]))av.push(Number(parts[q]));
  }
  if(!av.length){var fm=/===FREQS===\s*\n([\s\S]*)/.exec(s);if(fm)av=fm[1].trim().split(/\s+/).filter(function(x){return /^\d+$/.test(x);}).map(Number);}
  o.list=av;
  // 节点类型推断
  var p2=o.path||'';
  if(p2.indexOf('kgsl')>=0)o.kind='qcom-kgsl';
  else if(p2.indexOf('gpufreq')>=0)o.kind='mtk-gpufreq';
  else if(p2.indexOf('/sys/class/devfreq/')>=0){
    var dname=p2.split('/')[4]||'devfreq';o.kind='devfreq-'+dname;
  }
  else if(o.cur)o.kind='generic';
  o.curMhz=toMhz(o.cur);o.maxMhz=toMhz(o.max);
  S.gpu=o;
}
'''
t = t[:a] + new_gpu + t[b:]

# ================= 并发采集 =================
collect = r'''
/* ================= v1.4：分段采集 + 状态诊断 ================= */
var COLLECT=[
  {k:'soc',  label:'设备属性',   cmd:'soc',     parse:function(o){parseSoc(o);}},
  {k:'cpu',  label:'CPU 策略与逐核',cmd:'cpu',  parse:function(o){parseCpu(o);parseCoreList(o);}},
  {k:'gpu',  label:'GPU 频率节点', cmd:'gpu',   parse:function(o){parseGpu(o);}},
  {k:'bat',  label:'电池 / power_supply',cmd:'bat',parse:function(o){parseBat(o);}},
  {k:'thermal',label:'温度热区',  cmd:'thermal',parse:function(o){parseThermal(o);}},
  {k:'mem',  label:'内存',       cmd:'mem',    parse:function(o){parseMem(o);}}
];
function collectAll(cb,opts){
  opts=opts||{};
  var n=COLLECT.length,done=0,finished=false,items=new Array(n);
  var t0=Date.now();
  var timer=setTimeout(function(){
    if(finished)return;finished=true;
    for(var i=0;i<n;i++)if(!items[i])items[i]={k:COLLECT[i].k,label:COLLECT[i].label,ok:false,
      timeout:true,mode:'—',code:-1,ms:Date.now()-t0,len:0,err:'未在时限内返回',head:'',out:''};
    S.probeItems=items;S.lastCollect=Date.now();S.collectMs=Date.now()-t0;
    saveProbeRaw(items);
    if(cb)cb(items);
  },opts.timeout||7000);
  for(var i=0;i<n;i++)(function(c,idx){
    var st=Date.now();
    sh(CMD[c.cmd],function(r){
      var out=String(r.out||''),err=String(r.err||'');
      try{c.parse(out);}catch(e){err+=' [parse] '+e;}
      items[idx]={k:c.k,label:c.label,ok:out.length>0,mode:r.mode||'—',code:r.code,
        ms:Date.now()-st,len:out.length,err:err,
        head:out.split('\n').slice(0,3).join(' / ').slice(0,160),out:out};
      done++;
      if(done>=n&&!finished){
        finished=true;clearTimeout(timer);
        S.probeItems=items;S.lastCollect=Date.now();S.collectMs=Date.now()-t0;
        saveProbeRaw(items);
        if(cb)cb(items);
      }
    },'auto');
  })(COLLECT[i],i);
}
function saveProbeRaw(items){
  var a=['星野调度 · 分段采集原始输出',nowStr(),''];
  for(var i=0;i<items.length;i++){
    var it=items[i];
    a.push('===== '+it.label+' ['+it.k+'] '+(it.ok?'OK':'FAIL')+' '+(it.ms||0)+'ms =====');
    a.push(it.out||'(无输出)');
    if(it.err)a.push('[stderr] '+it.err);
    a.push('');
  }
  S.probeRaw=a.join('\n');
  S.freqHist=S.freqHist||[];
  S.freqHist.push({t:Date.now(),cpu:S.cpu.avgFreq?toMhz(S.cpu.avgFreq):0,
    gpu:S.gpu.curMhz||0,temp:S.cpu.maxTemp||0,bat:S.bat.level||0});
  if(S.freqHist.length>40)S.freqHist.shift();
  S.lastSample=Date.now();
}
function diagText(){
  var a=['星野调度 · 采集诊断',nowStr(),
    '引擎：'+(S.engine||'auto')+' · Root：'+(rootOK()?'已授权':'未授权')+' · Shizuku：'+(shizukuOK()?'已授权':'未授权'),
    '上次采集：'+(S.lastCollect?new Date(S.lastCollect).toLocaleTimeString():'—')+' 耗时 '+(S.collectMs||0)+'ms',''];
  var items=S.probeItems||[];
  for(var i=0;i<items.length;i++){
    var it=items[i];
    a.push('['+(it.ok?'OK':'FAIL')+'] '+it.label+'  '+it.mode+'  code='+it.code+'  '+(it.ms||0)+'ms  '+it.len+' 字符');
    if(it.head)a.push('  头几行：'+it.head);
    if(it.err)a.push('  err：'+it.err.slice(0,300));
  }
  a.push('','—— 解析结果 ——');
  a.push('平台：'+S.vendor+' · '+S.soc);
  a.push('CPU 策略 '+S.cpu.policies.length+' 组 / 逐核 '+S.cores.length+' 个 / 平均 '+mhz(S.cpu.avgFreq)+' MHz');
  a.push('GPU：'+S.gpu.platform+' 当前 '+gpuVal()+' MHz 上限 '+gpuMaxVal()+' MHz 路径 '+(S.gpu.path||'无'));
  a.push('电池：'+batLvStr()+' 温度 '+batTempStr()+' 来源 '+(S.bat.src||'无'));
  a.push('温度：最高 '+tempStr()+' / '+S.thermal.length+' 个热区');
  a.push('内存：'+fmtB(S.mem.used)+' / '+fmtB(S.mem.total));
  a.push('','说明：v1.4 起 6 段采集各自独立执行，单段失败不影响其它；本文件不含账号或隐私上传。');
  return a.join('\n');
}
'''
rep("function parseFps(txt){", collect + "\nfunction parseFps(txt){")

# ================= 替换 refreshAll / refreshMetrics =================
rep('''function refreshAll(cb){
  sh(CMD.freqAll,function(r){
    parseFreqAll(r.out);
    renderCurrent();
    if(cb)cb();
  });
}''',
'''function refreshAll(cb){
  collectAll(function(){renderCurrent();if(cb)cb();});
}''')

rep('''function refreshMetrics(){
  sh(CMD.freqAll,function(r){parseFreqAll(r.out);renderCurrent();});
}''',
'''function refreshMetrics(){
  collectAll(function(){renderCurrent();});
}''')

# freqSample / batteryScan / probeScan
rep('''function freqSample(){
  sh(CMD.freqAll,function(r){
    parseFreqAll(r.out);
    if(path()==='freqs')renderFreqs();
  });
}''',
'''function freqSample(){
  collectAll(function(){
    if(path()==='freqs')renderFreqs();
    else renderCurrent();
  });
}''')

rep('''function batteryScan(){
  sh(CMD.freqAll,function(r){
    parseFreqAll(r.out);
    if(path()==='battery')renderBattery();
    toast(S.bat.src?('电池已刷新 · '+S.bat.src):'电池已刷新，未读到有效节点');
  });
}''',
'''function batteryScan(){
  collectAll(function(){
    if(path()==='battery')renderBattery();
    toast(S.bat.src?('电池已刷新 · '+S.bat.src):'电池已刷新，未读到有效节点');
  });
}''')

rep('''function probeScan(){
  sh(CMD.probeAll,function(r){
    parseFreqAll(r.out);
    S.probeRaw=r.out||'';
    if(path()==='probe')renderProbe();
    toast('节点探测完成');
  });
}''',
'''function probeScan(){
  collectAll(function(items){
    if(path()==='probe')renderProbe();
    var bad=0;for(var i=0;i<items.length;i++)if(!items[i].ok)bad++;
    toast(bad?('探测完成 · '+bad+' 段未读到，点采集诊断看详情'):'节点探测完成 · 6 段全部有输出');
  });
}''')

# ================= S 状态字段 =================
rep("""  probe:{},probeRaw:'',lastSample:0,""",
"""  probe:{},probeRaw:'',lastSample:0,
  probeItems:[],lastCollect:0,collectMs:0,readPath:'',readResult:'',""")

open(P, "w", encoding="utf-8").write(t)
print("PROBE14 PATCHED | COLLECT:", "var COLLECT=[" in t,
      "| no nested quotes:", 'echo "  $k=$(cat "$d/$k"' not in t,
      "| CURCAND:", "CURCAND=" in t,
      "| collectAll:", "function collectAll(" in t,
      "| old refreshAll gone:", "sh(CMD.freqAll,function(r){\n    parseFreqAll" not in t)
