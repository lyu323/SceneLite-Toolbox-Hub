#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.6 预览自检：新增两页、流畅度机制与数据的断言。"""
P = "preview_scene.py"
s = open(P, encoding="utf-8").read()

def rep(a, b, must=True):
    global s
    if must and a not in s:
        raise SystemExit("ANCHOR: " + a[:190].replace("\n", " "))
    s = s.replace(a, b, 1)

rep('''         "#/tweaks", "#/ecosystem", "#/upstream"]''',
'''         "#/tweaks", "#/ecosystem", "#/upstream",
         "#/perf", "#/diff"]''')
rep('''    ("#/upstream", "/data/workspace/星野调度_上游核心.png"),
]''',
'''    ("#/upstream", "/data/workspace/星野调度_上游核心.png"),
    ("#/perf", "/data/workspace/星野调度_体验设置.png"),
    ("#/diff", "/data/workspace/星野调度_采集对比.png"),
]''')

rep("""  safe('csv',function(){if(reportCsv().indexOf('项目,数值')<0)ERR.push('csv bad');""",
"""  safe('perf',function(){
    go('#/perf');renderPerf();perfLite();perfLite();perfLow();perfLow();
    perfInterval(2500);perfSave();perfClear('logs');perfClear('hist');
    if(!S.snapshots)ERR.push('snapshots missing');
    if(!S.collectQ)ERR.push('collect queue missing');
  });
  safe('diff',function(){
    go('#/diff');renderDiff();diffNow();diffNow();diffText();diffPick(0);
    diffSet('a',0);dlSave('x',diffText(),'txt');
    if((S.snapshots||[]).length<2)ERR.push('snapshots too few');
    if(diffText().indexOf('采集对比')<0)ERR.push('diff text bad');
  });
  safe('nodefav',function(){
    go('#/node');renderNode();
    var e=$('nodePath');if(e)e.value='/sys/class/devfreq/ged/cur_freq';
    nodeFavAdd();if(!(S.nodeFavs||[]).length)ERR.push('node fav failed');
    nodeFavClear();if((S.nodeFavs||[]).length)ERR.push('node fav clear failed');
  });
  safe('perf-mech',function(){
    go('#/home');softRefresh();
    if(!document.getElementById('metricGrid'))ERR.push('metricGrid missing');
    if(!patchMetrics())ERR.push('patchMetrics failed');
    debounce('unit',function(){},10);
  });
  safe('csv',function(){if(reportCsv().indexOf('项目,数值')<0)ERR.push('csv bad');""")

rep("""      if(CORE_TOTAL!==4380)ERR.push('core total wrong: '+CORE_TOTAL);""",
"""      if(CORE_TOTAL!==4380)ERR.push('core total wrong: '+CORE_TOTAL);
      if((S.snapshots||[]).length<2)ERR.push('snapshots empty');
      if(!(S.collectCount>0))ERR.push('collect count zero');
      if(S.collectBusy)ERR.push('collect lock stuck');
      if(diffText().indexOf('CPU 平均频率')<0)ERR.push('diff fields missing');
      go('#/home');renderHome();
      if(!document.querySelector('[data-m="cpu"] .mv'))ERR.push('metric value node missing');
      var before=document.querySelector('[data-m="cpu"] .mv').textContent;
      S.cpu.avgFreq=2500000;softRefresh();
      var after=document.querySelector('[data-m="cpu"] .mv').textContent;
      if(before===after&&String(mhz(2500000))!==after)ERR.push('soft refresh did not patch value');""")

open(P, "w", encoding="utf-8").write(s)
print("PREVIEW16 | pages:", "#/diff" in s, "| asserts:", "soft refresh did not patch value" in s)
