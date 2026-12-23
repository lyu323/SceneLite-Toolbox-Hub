#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.5 预览桩：GPU 内核字段、系统状态段、新页自检与断言。"""
P = "preview_scene.py"
s = open(P, encoding="utf-8").read()

def rep(a, b, cnt=1, must=True):
    global s
    if must and a not in s:
        raise SystemExit("ANCHOR: " + a[:170].replace("\n", " "))
    s = s.replace(a, b, cnt)

GPUINFO = """===GPUINFO===
GPU_MODEL=Mali-G720-Immortalis MC12
GPU_BUSY=0
GPU_CLOCKMHZ=850
GPU_FREQTABLE=200 350 500 650 850 1000 1150
GPU_GOVERNOR=ged_dvfs
GPU_TEMP=38500
GPU_MINCLK=200
GPU_MAXCLK=1150
GPU_DEVFREQ_GOV=ged_dvfs
GPU_UTIL=12
===GPUINFO_END==="""

SYS = """===SYS===
SYS_REFRESH=120.0
SYS_MINREFRESH=60.0
SYS_ANIM=1.0
SYS_TRANS=1.0
SYS_DURATION=1.0
SYS_BRIGHT=128
SYS_TIMEOUT=600000
SYS_POWER=mBatterySaver=false
SYS_FIXEDPERF=0
SYS_FREEZER=device_default
SYS_ADAPTIVE=1
SYS_DENSITY=Physical density: 440
SYS_SIZE=Physical size: 1080x2400
SYS_THERMAL=mCurrentThermalStatus=0
===SYS_END==="""

# 1) 在 MOCK 变量声明里注入 GPUINFO / SYS 字符串（用 JS 拼接最简单）
rep("""  var SOC=__SOC__, CPU=__CPU__, GPU=__GPU__, THERMAL=__THERMAL__, MEM=__MEM__, BAT=__BAT__,""",
"""  var SOC=__SOC__, CPU=__CPU__, GPU=__GPU__, THERMAL=__THERMAL__, MEM=__MEM__, BAT=__BAT__,
      GPUINFO=__GPUINFO__, SYS=__SYS__,""")

# 2) outs 分支
rep("""    if(c.indexOf('===CURCAND===')>=0) return GPU;""",
"""    if(c.indexOf('===SYS===')>=0) return SYS;
    if(c.indexOf('===CURCAND===')>=0) return GPU+GPUINFO;""")

rep("""ENV_MAP=__ENVMAP__;""", """ENV_MAP=__ENVMAP__;""")

# 3) MOCK 替换链
rep("""MOCK = (MOCK.replace("__FREQOUT__", FREQ_OUT)""",
"""MOCK = (MOCK.replace("__GPUINFO__", json.dumps(GPUINFO, ensure_ascii=False))
        .replace("__SYS__", json.dumps(SYS, ensure_ascii=False))
        .replace("__FREQOUT__", FREQ_OUT)""")

# 4) PAGES / SHOTS
rep('''         "#/diag", "#/node", "#/history"]''',
'''         "#/diag", "#/node", "#/history",
         "#/tweaks", "#/ecosystem", "#/upstream"]''')

rep('''    ("#/history", "/data/workspace/星野调度_历史曲线.png"),
]''',
'''    ("#/history", "/data/workspace/星野调度_历史曲线.png"),
    ("#/tweaks", "/data/workspace/星野调度_性能配置.png"),
    ("#/ecosystem", "/data/workspace/星野调度_开源生态.png"),
    ("#/upstream", "/data/workspace/星野调度_上游核心.png"),
]''')

# 5) 冒烟
rep("""  safe('csv',function(){if(reportCsv().indexOf('项目,数值')<0)ERR.push('csv bad');""",
"""  safe('tweaks',function(){
    go('#/tweaks');renderTweaks();sysWrite(0);closeSheet();
  });
  safe('ecosystem',function(){
    go('#/ecosystem');renderEcosystem();ecoText();
    S.ecoQuery='Shizuku';renderEcosystem();S.ecoQuery='';
    dlSave('x',ecoText(),'txt');
  });
  safe('upstream',function(){
    go('#/upstream');renderUpstream();coreText();coreCount();
    S.coreQuery='mtk';renderUpstream();S.coreQuery='';
    dlSave('x',coreText(),'txt');
  });
  safe('csv',function(){if(reportCsv().indexOf('项目,数值')<0)ERR.push('csv bad');""")

# 6) 断言：7 段 + GPU 内核字段 + 新常量
rep("""      if((S.probeItems||[]).length!==6)ERR.push('probe items not 6: '+(S.probeItems||[]).length);""",
"""      if((S.probeItems||[]).length!==7)ERR.push('probe items not 7: '+(S.probeItems||[]).length);
      if(S.gpu.model!=='Mali-G720-Immortalis MC12')ERR.push('gpu model wrong: '+S.gpu.model);
      if(S.gpu.busy!==0)ERR.push('gpu busy wrong: '+S.gpu.busy);
      if(S.gpu.governor!=='ged_dvfs')ERR.push('gpu governor wrong: '+S.gpu.governor);
      if(Math.abs(S.gpu.temp-38.5)>0.2)ERR.push('gpu temp wrong: '+S.gpu.temp);
      if(S.sys.refresh!=='120.0')ERR.push('sys refresh wrong: '+S.sys.refresh);
      if(CORE_TOTAL!==4380)ERR.push('core total wrong: '+CORE_TOTAL);
      if(!CORE_GROUPS||Object.keys(CORE_GROUPS).length<6)ERR.push('core groups empty');
      if(!ECO.length||!TWEAKS.length)ERR.push('eco/tweaks empty');
      if(coreText().indexOf('上游核心源码清单')<0)ERR.push('core text bad');
      if(ecoText().indexOf('开源生态调研')<0)ERR.push('eco text bad');""")

# 7) 容错断言里保留 sys
rep("""      if(!S.cpu.policies.length||!S.gpu.cur||!S.mem.total||!S.bat.level)ERR.push('tolerance: other segments lost');""",
"""      if(!S.cpu.policies.length||!S.gpu.cur||!S.mem.total||!S.bat.level||!S.sys.refresh)ERR.push('tolerance: other segments lost');""")

# 8) 诊断页显示 7 段
rep("""      if($('view').innerHTML.indexOf('FAIL')<0)ERR.push('diag fail card missing');""",
"""      if($('view').innerHTML.indexOf('FAIL')<0)ERR.push('diag fail card missing');""")

open(P, "w", encoding="utf-8").write(s)
print("PREVIEW15 | GPUINFO:", "__GPUINFO__" in s, "| SYS:", "__SYS__" in s,
      "| pages:", "#/upstream" in s, "| asserts:", "CORE_TOTAL" in s)
