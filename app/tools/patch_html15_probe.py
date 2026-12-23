#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.5 采集增强：
- GPU 增加 KGSL 内核侧全字段（gpu_model / busy% / clock_mhz / freq_table_mhz /
  governor / temp / min|max_clock_mhz）与 Mali 利用率，来源见调研资料。
- 新增第 7 段 sys：系统级可读写状态（刷新率 / 动画缩放 / 省电 / 固定性能 /
  冻结器 / 温控状态），这些是 Shizuku shell 就能操作的玩机工具常见能力。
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

GPUINFO = "\n".join([
    "echo ===GPUINFO===",
    "echo GPU_MODEL=$(cat /sys/class/kgsl/kgsl-3d0/gpu_model 2>/dev/null)",
    "echo GPU_BUSY=$(cat /sys/class/kgsl/kgsl-3d0/gpu_busy_percentage 2>/dev/null)",
    "echo GPU_CLOCKMHZ=$(cat /sys/class/kgsl/kgsl-3d0/clock_mhz 2>/dev/null)",
    "echo GPU_FREQTABLE=$(cat /sys/class/kgsl/kgsl-3d0/freq_table_mhz 2>/dev/null)",
    "echo GPU_GOVERNOR=$(cat /sys/class/kgsl/kgsl-3d0/devfreq/governor 2>/dev/null)",
    "echo GPU_TEMP=$(cat /sys/class/kgsl/kgsl-3d0/temp 2>/dev/null)",
    "echo GPU_MINCLK=$(cat /sys/class/kgsl/kgsl-3d0/min_clock_mhz 2>/dev/null)",
    "echo GPU_MAXCLK=$(cat /sys/class/kgsl/kgsl-3d0/max_clock_mhz 2>/dev/null)",
    "echo GPU_DEVFREQ_GOV=$(cat /sys/class/devfreq/ged/governor 2>/dev/null)",
    "echo GPU_UTIL=$(cat /proc/mali/utilization 2>/dev/null)",
    "echo ===GPUINFO_END===",
])

SYS = "\n".join([
    "echo ===SYS===",
    "echo SYS_REFRESH=$(settings get system peak_refresh_rate 2>/dev/null)",
    "echo SYS_MINREFRESH=$(settings get system min_refresh_rate 2>/dev/null)",
    "echo SYS_ANIM=$(settings get global window_animation_scale 2>/dev/null)",
    "echo SYS_TRANS=$(settings get global transition_animation_scale 2>/dev/null)",
    "echo SYS_DURATION=$(settings get global animator_duration_scale 2>/dev/null)",
    "echo SYS_BRIGHT=$(settings get system screen_brightness 2>/dev/null)",
    "echo SYS_TIMEOUT=$(settings get system screen_off_timeout 2>/dev/null)",
    "echo SYS_POWER=$(dumpsys power 2>/dev/null | grep -i -m1 'mBatterySaver')",
    "echo SYS_FIXEDPERF=$(settings get global fixed_performance_mode 2>/dev/null)",
    "echo SYS_FREEZER=$(settings get global cached_apps_freezer 2>/dev/null)",
    "echo SYS_ADAPTIVE=$(settings get global adaptive_battery_management_enabled 2>/dev/null)",
    "echo SYS_DENSITY=$(wm density 2>/dev/null)",
    "echo SYS_SIZE=$(wm size 2>/dev/null)",
    "echo SYS_THERMAL=$(dumpsys thermalservice 2>/dev/null | grep -i -E 'mCurrentThermalStatus|ThermalStatus' | head -3)",
    "echo ===SYS_END===",
])

# 1) GPU 命令追加 GPUINFO 段
_old_gpu = __import__('re').search(r'  gpu:("(?:[^"\\]|\\.)*")', t).group(1)
rep('  gpu:' + _old_gpu + ',',
    '  gpu:' + jsq(eval(_old_gpu) + "\n" + GPUINFO) + ',')

# 2) 新增 CMD.sys
rep('  mem:"', '  sys:' + jsq(SYS) + ',\n  mem:"')

# 3) parseGpu 增加内核字段解析
rep("""  o.curMhz=toMhz(o.cur);o.maxMhz=toMhz(o.max);
  S.gpu=o;
}""",
"""  // ---- v1.5：KGSL 内核侧字段 ----
  var gv=function(k){var mm=new RegExp('^'+k+'=(.*)$','m').exec(s);return mm?mm[1].trim():'';};
  o.model=gv('GPU_MODEL')||'';
  var busy=gv('GPU_BUSY').replace(/[^0-9.]/g,'');o.busy=busy?num(busy):null;
  var cm=gv('GPU_CLOCKMHZ');o.clockMhz=cm?num(cm):null;
  var ft=gv('GPU_FREQTABLE');
  if(ft){o.freqTable=ft.split(/[\\s,]+/).filter(function(x){return /^\\d+$/.test(x);}).map(Number);}
  else o.freqTable=[];
  o.governor=gv('GPU_GOVERNOR')||gv('GPU_DEVFREQ_GOV')||'';
  var gt=gv('GPU_TEMP');o.temp=gt?toCelsius(gt):null;
  var gmin=gv('GPU_MINCLK');o.minClockMhz=gmin?num(gmin):null;
  var gmax=gv('GPU_MAXCLK');o.maxClockMhz=gmax?num(gmax):null;
  var gu=gv('GPU_UTIL').replace(/[^0-9.]/g,'');o.util=gu?num(gu):null;
  if(o.freqTable.length&&!o.list.length)o.list=o.freqTable.map(function(v){return v*1000000;});
  if(o.maxClockMhz&&!o.maxMhz)o.maxMhz=o.maxClockMhz;
  o.curMhz=toMhz(o.cur);o.maxMhz=toMhz(o.max);
  if(!o.curMhz&&o.clockMhz)o.curMhz=o.clockMhz;
  if(!o.maxMhz&&o.maxClockMhz)o.maxMhz=o.maxClockMhz;
  S.gpu=o;
}""")

# 4) parseSys + COLLECT 第 7 段
collect_add = r'''
/* ================= v1.5：系统级状态 ================= */
function sysVal(s){s=String(s==null?'':s).trim();return (!s||s==='null'||s==='None')?'—':s;}
function parseSys(txt){
  var s=String(txt||''),o={raw:s};
  var re=/^SYS_(\w+)=(.*)$/gm,m;
  while((m=re.exec(s))!==null)o[m[1].toLowerCase()]=sysVal(m[2]);
  S.sys=o;
}
'''
rep("function parseFps(txt){", collect_add + "\nfunction parseFps(txt){")

rep("""  {k:'mem',  label:'内存',       cmd:'mem',    parse:function(o){parseMem(o);}}
];""",
"""  {k:'mem',  label:'内存',       cmd:'mem',    parse:function(o){parseMem(o);}},
  {k:'sys',  label:'系统级状态',  cmd:'sys',    parse:function(o){parseSys(o);}}
];""")

# 5) diagText 补充 GPU 内核字段与系统状态
rep("""  a.push('GPU：'+S.gpu.platform+' 当前 '+gpuVal()+' MHz 上限 '+gpuMaxVal()+' MHz 路径 '+(S.gpu.path||'无'));""",
"""  a.push('GPU：'+S.gpu.platform+' 当前 '+gpuVal()+' MHz 上限 '+gpuMaxVal()+' MHz 路径 '+(S.gpu.path||'无'));
  a.push('  型号 '+(S.gpu.model||'—')+' · 负载 '+(S.gpu.busy!=null?S.gpu.busy+'%':'—')
    +' · 调速器 '+(S.gpu.governor||'—')+' · 温度 '+(S.gpu.temp!=null?S.gpu.temp+'°C':'—'));""")

rep("""  a.push('内存：'+fmtB(S.mem.used)+' / '+fmtB(S.mem.total));""",
"""  a.push('内存：'+fmtB(S.mem.used)+' / '+fmtB(S.mem.total));
  var sy=S.sys||{};
  a.push('刷新率：'+(sy.refresh||'—')+' · 动画：'+(sy.anim||'—')+' · 省电：'+(sy.power||'—'));""")

# 6) S 状态字段
rep("""  histLive:false,histTimer:null,""",
"""  histLive:false,histTimer:null,sys:{},ecoQuery:'',coreQuery:'',""")

open(P, "w", encoding="utf-8").write(t)
print("PROBE15 | GPUINFO:", "===GPUINFO===" in t, "| CMD.sys:", '  sys:"' in t,
      "| COLLECT 7:", t.count("{k:'")>=7, "| parseSys:", "function parseSys(" in t)
