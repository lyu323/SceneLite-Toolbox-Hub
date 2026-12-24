#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.7 预览自检：三档门禁、切档、能力矩阵与升级引导。"""
P = "preview_scene.py"
s = open(P, encoding="utf-8").read()

def rep(a, b, must=True):
    global s
    if must and a not in s:
        raise SystemExit("ANCHOR: " + a[:190].replace("\n", " "))
    s = s.replace(a, b, 1)

rep('''         "#/perf", "#/diff"]''', '''         "#/perf", "#/diff", "#/tier"]''')
rep('''    ("#/diff", "/data/workspace/星野调度_采集对比.png"),
]''', '''    ("#/diff", "/data/workspace/星野调度_采集对比.png"),
    ("#/tier", "/data/workspace/星野调度_权限档位.png"),
]''')

rep("""  safe('csv',function(){if(reportCsv().indexOf('项目,数值')<0)ERR.push('csv bad');""",
"""  safe('tier',function(){
    go('#/tier');renderTier();tierWhy();
    if(real>=2){tierDeepProbe();closeSheet();}
    if(typeof tierDeepProbe!=='function')ERR.push('deep probe missing');
    if(!TIER_CAPS.length||TIER_CAPS.length<10)ERR.push('tier caps too few');
    var real=tierReal();
    if(!canTier(1))ERR.push('tier1 should always pass');
    tierSet(1);
    if(tier()!==1)ERR.push('tierSet(1) failed: '+tier());
    if(guardTier(2,'冒烟测试'))ERR.push('guardTier(2) leaked at basic');
    if(guardTier(3,'冒烟测试'))ERR.push('guardTier(3) leaked at basic');
    closeSheet();
    sysWrite(0);closeSheet();          // 基础档应被拦下
    termRun();closeSheet();            // 基础档终端应被拦下
    tierSet(2);
    if(tier()!==Math.min(2,real))ERR.push('tierSet(2) failed');
    if(real>=2&&!guardTier(2,'冒烟测试'))ERR.push('guardTier(2) blocked at shizuku');
    if(real<3&&guardTier(3,'冒烟测试'))ERR.push('guardTier(3) leaked at shizuku');
    closeSheet();
    if(real>=3){tierSet(3);if(!guardTier(3,'冒烟测试'))ERR.push('guardTier(3) blocked at root');closeSheet();}
    tierSet('auto');
    if(tier()!==real)ERR.push('tier auto restore failed: '+tier()+' vs '+real);
    go('#/perm');renderPerm();permPick('shizuku');
    if(S.tierCap!==2&&tierReal()>=2)ERR.push('permPick shizuku not linked to tier');
    tierSet('auto');go('#/home');
  });
  safe('csv',function(){if(reportCsv().indexOf('项目,数值')<0)ERR.push('csv bad');""")

rep("""      if(CORE_TOTAL!==4380)ERR.push('core total wrong: '+CORE_TOTAL);""",
"""      if(CORE_TOTAL!==4380)ERR.push('core total wrong: '+CORE_TOTAL);
      if(tier()!==tierReal())ERR.push('tier not auto after smoke');
      if(!TIER_CAPS.filter(function(x){return x.t===2;}).length)ERR.push('shizuku caps missing');
      if(!TIER_CAPS.filter(function(x){return x.t===3;}).length)ERR.push('root caps missing');""")

open(P, "w", encoding="utf-8").write(s)
print("PREVIEW17 | tier page:", "#/tier" in s, "| asserts:", "guardTier(2) leaked at basic" in s)
