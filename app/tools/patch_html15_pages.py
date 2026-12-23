#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.5 新页：性能配置（结合 Shizuku 类工具）、开源生态、上游核心源码清单。"""
import json, os

P = "assets/index.html"
t = open(P, encoding="utf-8").read()

def rep(a, b, cnt=1, must=True):
    global t
    if must and a not in t:
        raise SystemExit("ANCHOR: " + a[:170].replace("\n", " "))
    t = t.replace(a, b, cnt)

def jsq(s):
    return json.dumps(s, ensure_ascii=False)

# ---------- 数据：GitHub 调研结果 ----------
verified = json.load(open("/data/workspace/out/gh_verified.json"))
ECO = []
for r in verified:
    ECO.append({
        "n": r["full_name"], "s": r["stars"], "l": r["license"] or "—",
        "d": r["desc"], "u": "https://github.com/" + r["full_name"],
        "g": "核心框架 / 内核管理" if r["full_name"] in (
            "RikkaApps/Shizuku", "topjohnwu/Magisk", "tiann/KernelSU", "bmax121/APatch",
            "Grarak/KernelAdiutor", "SmartPack/SmartPack-Kernel-Manager") else "工具 / 资料",
    })
ECO += [
    {"n":"aianime0012-coder/ShizuPulse","s":11,"l":"GPL-3.0","g":"Shizuku 性能配置",
     "d":"Shizuku 电源与性能档位管理：省电、固定性能模式、刷新率、动画缩放、缓存冻结、Game Mode 与遥测",
     "u":"https://github.com/aianime0012-coder/ShizuPulse"},
    {"n":"zenithblue-oss/mkm","s":0,"l":"GPL-3.0","g":"Shizuku 性能配置",
     "d":"Minimal Kernel Manager：Kotlin/Compose，CPU/GPU/Swap 管理与监控，Shizuku/Root/Sui 双路径",
     "u":"https://github.com/zenithblue-oss/mkm"},
    {"n":"timschneeb/awesome-shizuku","s":11384,"l":"NOASSERTION","g":"工具 / 资料",
     "d":"Shizuku 生态精选清单，覆盖显示管理、自动化、音频、系统增强等大量开源玩机工具",
     "u":"https://github.com/timschneeb/awesome-shizuku"},
]
# 上游本身也列入
ECO.append({"n":"xingyeovo/HoshinoScene-oss","s":119,"l":"MIT","g":"上游工程",
 "d":"星野Scene 开源工程：CPU/GPU 调频、温控、帧率监控；本仓库 references/ 收录其核心源码",
 "u":"https://github.com/xingyeovo/HoshinoScene-oss"})

# ---------- 数据：上游核心文件清单 ----------
CORE = []
base = "/data/workspace/upstream_core"
for root, dirs, files in os.walk(base):
    for f in files:
        p = os.path.join(root, f)
        rel = os.path.relpath(p, base).replace("\\", "/")
        CORE.append({"p": rel, "z": os.path.getsize(p)})
CORE.sort(key=lambda x: x["p"])

def core_group(p):
    if p.startswith("app/src/main/java/"): return "Java 源码（jadx 还原）"
    if p.startswith("app/src/main/assets/kr-script/"): return "kr-script 平台脚本"
    if p.startswith("app/src/main/assets/"): return "Assets 资源与配置"
    if p.startswith("app/src/main/res/"): return "Android 资源"
    if p.startswith("native/"): return "Native / BPF / 反汇编"
    if p.startswith("tools/"): return "工程还原工具"
    if p.startswith("docs/"): return "文档"
    if p.startswith("gradle/") or p in ("build.gradle","settings.gradle","gradle.properties"): return "Gradle 配置"
    return "根目录 / 其它"

GROUPS = {}
for c in CORE:
    GROUPS.setdefault(core_group(c["p"]), []).append(c["p"])

TWEAKS = [
    {"g":"省电与性能模式","n":"关闭省电模式","c":"cmd power set-mode 0 2>/dev/null; settings put global low_power 0 2>/dev/null","d":"恢复正常性能策略"},
    {"g":"省电与性能模式","n":"开启省电模式","c":"cmd power set-mode 1 2>/dev/null; settings put global low_power 1 2>/dev/null","d":"限制后台与性能以省电"},
    {"g":"省电与性能模式","n":"固定性能模式 开","c":"settings put global fixed_performance_mode 1 2>/dev/null","d":"Android 11+，减少频率波动"},
    {"g":"省电与性能模式","n":"固定性能模式 关","c":"settings put global fixed_performance_mode 0 2>/dev/null","d":"恢复默认 DVFS"},
    {"g":"刷新率","n":"刷新率 自动","c":"settings delete system peak_refresh_rate 2>/dev/null; settings delete system min_refresh_rate 2>/dev/null","d":"交给系统自适应"},
    {"g":"刷新率","n":"锁定 60 Hz","c":"settings put system peak_refresh_rate 60 2>/dev/null; settings put system min_refresh_rate 60 2>/dev/null","d":"省电优先"},
    {"g":"刷新率","n":"锁定 120 Hz","c":"settings put system peak_refresh_rate 120 2>/dev/null; settings put system min_refresh_rate 120 2>/dev/null","d":"流畅优先，耗电增加"},
    {"g":"动画缩放","n":"动画 1.0x（默认）","c":"settings put global window_animation_scale 1.0 2>/dev/null; settings put global transition_animation_scale 1.0 2>/dev/null; settings put global animator_duration_scale 1.0 2>/dev/null","d":"恢复系统默认"},
    {"g":"动画缩放","n":"动画 0.5x","c":"settings put global window_animation_scale 0.5 2>/dev/null; settings put global transition_animation_scale 0.5 2>/dev/null; settings put global animator_duration_scale 0.5 2>/dev/null","d":"更跟手"},
    {"g":"动画缩放","n":"动画 0x（关闭）","c":"settings put global window_animation_scale 0 2>/dev/null; settings put global transition_animation_scale 0 2>/dev/null; settings put global animator_duration_scale 0 2>/dev/null","d":"最快响应，部分界面可能突兀"},
    {"g":"后台与冻结","n":"缓存应用冻结 开","c":"settings put global cached_apps_freezer enabled 2>/dev/null","d":"减少后台耗电"},
    {"g":"后台与冻结","n":"缓存应用冻结 关","c":"settings put global cached_apps_freezer disabled 2>/dev/null","d":"后台更活跃"},
    {"g":"后台与冻结","n":"冻结器 跟随设备默认","c":"settings put global cached_apps_freezer device_default 2>/dev/null","d":"恢复出厂策略"},
    {"g":"一键恢复","n":"恢复常用默认","c":"settings put global window_animation_scale 1.0 2>/dev/null; settings put global transition_animation_scale 1.0 2>/dev/null; settings put global animator_duration_scale 1.0 2>/dev/null; settings delete system peak_refresh_rate 2>/dev/null; settings delete system min_refresh_rate 2>/dev/null; cmd power set-mode 0 2>/dev/null","d":"动画 / 刷新率 / 省电一键回默认"},
]

pages = r'''
/* ================= v1.5：性能配置（结合 Shizuku 系玩机工具） ================= */
var TWEAKS=__TWEAKS__;
var ECO=__ECO__;
var CORE_GROUPS=__CORE_GROUPS__;
function sysWrite(i){
  var k=TWEAKS[i];if(!k)return;
  var mode=(rootOK()?'Root':(shizukuOK()?'Shizuku':'普通权限'));
  if(mode==='普通权限'){
    openSheet('<h3>需要更高权限</h3><div class="sSub">'+esc(k.n)+'</div>'
     +'<div class="note warn">'+ic('warn')+'<div>修改系统设置需要 Shizuku 或 Root。当前只有普通应用权限，命令会失败。可先到「Shizuku 授权」页完成授权。</div></div>'
     +'<div class="btnRow"><button class="btn pri" onclick="closeSheet();go(\'#/shizuku\')">去授权</button><button class="btn" onclick="closeSheet()">取消</button></div>');
    return;
  }
  openConfirm('确认执行 · '+k.n,
    '执行引擎：'+mode+'\n作用：'+k.d+'\n\n命令：\n'+k.c,
    function(){
      sh(k.c,function(r){
        toast(r.ok?'已提交：'+k.n:'执行失败：'+(r.err||'未知'));
        setTimeout(function(){refreshAll(function(){if(path()==='tweaks')renderTweaks();});},700);
      },'auto');
    },'确认写入');
}
function renderTweaks(){
  var sy=S.sys||{},h=subHead('性能配置','#/me','<button class="btn sm" onclick="refreshAll(function(){renderTweaks()})">刷新</button>');
  h+='<div class="wrap"><div class="note">'+ic('info')+'<div>整合 GitHub 上 Shizuku 系玩机工具的常见能力：刷新率、动画缩放、省电与性能模式、缓存冻结。状态全部只读采集；每个写入都有二次确认，重启后可能失效。</div></div>';
  h+='<div class="card"><h4>当前状态<i></i></h4>'
   +kv('峰值 / 最低刷新率',(sy.refresh||'—')+' / '+(sy.minrefresh||'—'))
   +kv('窗口 / 过渡 / 动画时长',(sy.anim||'—')+' / '+(sy.trans||'—')+' / '+(sy.duration||'—'))
   +kv('省电状态',sy.power||'—')
   +kv('固定性能 / 冻结器',(sy.fixedperf||'—')+' / '+(sy.freezer||'—'))
   +kv('亮度 / 休眠',(sy.bright||'—')+' / '+(sy.timeout||'—'))
   +kv('分辨率 / 密度',(sy.size||'—')+' / '+(sy.density||'—'))
   +kv('温控状态',sy.thermal||'—')+'</div>';
  var lastG='';
  for(var i=0;i<TWEAKS.length;i++){
    var k=TWEAKS[i];
    if(k.g!==lastG){if(lastG)h+='</div>';h+='<div class="sec">'+esc(k.g)+'<i></i></div><div class="card">';lastG=k.g;}
    h+='<div class="row" style="display:flex;align-items:center;gap:8px;padding:7px 0;border-bottom:1px dashed rgba(255,255,255,.07)">'
     +'<div style="flex:1;min-width:0"><b style="font-size:11.5px;color:var(--txt)">'+esc(k.n)+'</b>'
     +'<div class="hint">'+esc(k.d)+'</div></div>'
     +'<button class="btn sm" onclick="sysWrite('+i+')">执行</button></div>';
  }
  if(lastG)h+='</div>';
  h+='<div class="note warn">'+ic('warn')+'<div>这些是系统设置写入，不是 sysfs 调频节点：Shizuku 通常即可执行，不需要 Root。改错一般不会变砖，但可能导致耗电异常或界面突兀，建议先记录当前值；本应用不提供 Root 方案。</div></div>';
  h+='<div class="btnRow"><button class="btn" onclick="go(\'#/ecosystem\')">开源生态</button>'
   +'<button class="btn" onclick="go(\'#/diag\')">采集诊断</button>'
   +'<button class="btn" onclick="go(\'#/home\')">返回概览</button></div></div>';
  $('view').innerHTML=h;
}

/* ================= v1.5：开源生态 ================= */
function ecoText(){
  var a=['星野调度 · GitHub 开源生态调研',nowStr(),'',
    '说明：以下项目为公开仓库元数据核对结果，仅供功能借鉴与资料索引，不代表与本应用有隶属关系。',''];
  for(var i=0;i<ECO.length;i++){
    var e=ECO[i];
    a.push('['+e.g+'] '+e.n+'  ★'+e.s+'  '+e.l);
    a.push('  '+e.d);a.push('  '+e.u);a.push('');
  }
  return a.join('\n');
}
function renderEcosystem(){
  var q=String(S.ecoQuery||'').toLowerCase();
  var h=subHead('开源生态','#/me','<button class="btn sm" onclick="dlSave(\'开源生态清单\',ecoText(),\'txt\')">导出</button>');
  h+='<div class="wrap"><div class="note">'+ic('info')+'<div>从 GitHub 核对并整理的开源玩机工具与资料：Shizuku / KernelSU / Magisk / APatch 权限框架，Kernel Adiutor、SmartPack 等内核管理，以及 Shizuku 生态清单。功能思路已结合进本应用，许可与来源一并保留。</div></div>';
  h+='<div class="card"><h4>筛选</h4><input class="in" id="ecoQ" placeholder="搜项目名 / 描述 / 分组" value="'+esc(S.ecoQuery||'')+'" oninput="S.ecoQuery=this.value;renderEcosystem()" style="width:100%">'
   +'<div class="hint" style="margin-top:6px">共 '+ECO.length+' 个项目 · '+ECO.filter(function(e){return !q||(e.n+e.d+e.g).toLowerCase().indexOf(q)>=0;}).length+' 条匹配</div></div>';
  var n=0;
  for(var i=0;i<ECO.length;i++){
    var e=ECO[i];
    if(q&&(e.n+' '+e.d+' '+e.g).toLowerCase().indexOf(q)<0)continue;
    n++;
    h+='<div class="ecoRow"><div class="ecoH"><b>'+esc(e.n)+'</b><span class="star">★ '+e.s+'</span></div>'
     +'<div class="ecoP">'+esc(e.d)+'</div><div class="ecoMeta">'
     +'<span class="lic">'+esc(e.l)+'</span><span>'+esc(e.g)+'</span>'
     +'<span style="cursor:pointer;color:var(--bl)" onclick="copyStr('+jsq(e.u)+')">复制链接</span>'
     +'<span style="cursor:pointer;color:var(--bl)" onclick="openUrl('+jsq(e.u)+')">打开仓库</span>'
     +'</div></div>';
  }
  if(!n)h+='<div class="empty">'+ic('info')+'<b>没有匹配项</b><p>换个关键词试试。</p></div>';
  h+='<div class="note warn">'+ic('warn')+'<div>各项目许可不同（Apache-2.0 / GPL-3.0 / MIT / NOASSERTION 等）。本应用只借鉴功能思路与公开节点知识，未复制其代码、签名密钥或包名；二次分发请遵守各自许可。</div></div>';
  h+='<div class="btnRow"><button class="btn pri" onclick="copyStr(ecoText())">复制清单</button>'
   +'<button class="btn" onclick="dlSave(\'开源生态清单\',ecoText(),\'txt\')">导出清单</button>'
   +'<button class="btn" onclick="go(\'#/upstream\')">上游核心</button></div></div>';
  $('view').innerHTML=h;
}

/* ================= v1.5：上游核心源码 ================= */
function coreCount(){var n=0;for(var g in CORE_GROUPS)if(CORE_GROUPS.hasOwnProperty(g))n+=CORE_GROUPS[g].length;return n;}
function coreText(){
  var a=['星野调度 · 上游核心源码清单',nowStr(),'',
    '来源：https://github.com/xingyeovo/HoshinoScene-oss （MIT License）',
    '本仓库 references/upstream-core/ 收录以下 '+coreCount()+' 个核心文件；完整归档见 references/upstream-full.tar.gz。',
    '说明：仅作公开源码参考与适配研究；未使用其签名密钥、原包名或反编译产物作为本应用代码。',''];
  for(var g in CORE_GROUPS){
    if(!CORE_GROUPS.hasOwnProperty(g))continue;
    a.push('===== '+g+'（'+CORE_GROUPS[g].length+'）=====');
    for(var i=0;i<CORE_GROUPS[g].length;i++)a.push('  '+CORE_GROUPS[g][i]);
    a.push('');
  }
  return a.join('\n');
}
function renderUpstream(){
  var q=String(S.coreQuery||'').toLowerCase(),cnt=coreCount();
  var h=subHead('上游核心','#/me','<button class="btn sm" onclick="dlSave(\'上游核心清单\',coreText(),\'txt\')">导出</button>');
  h+='<div class="wrap"><div class="note">'+ic('info')+'<div>上游 <b>xingyeovo/HoshinoScene-oss</b>（MIT）的公开工程已同步到本仓库 <b>references/</b>：'+cnt+' 个核心文件 + 完整源码归档。这里按类别浏览清单，可搜索、复制与导出；核心平台脚本知识已用于本应用的节点适配。</div></div>';
  h+='<div class="card"><h4>归档概览</h4>'
   +kv('上游仓库','xingyeovo/HoshinoScene-oss')
   +kv('许可','MIT License')
   +kv('核心文件',cnt+' 个')
   +kv('分组数',Object.keys(CORE_GROUPS).length+' 组')
   +kv('完整归档','references/upstream-full.tar.gz')
   +kv('核心目录','references/upstream-core/')+'</div>';
  h+='<div class="card"><input class="in" id="coreQ" placeholder="搜文件名 / 路径" value="'+esc(S.coreQuery||'')+'" oninput="S.coreQuery=this.value;renderUpstream()" style="width:100%"></div>';
  var shown=0;
  var gs=Object.keys(CORE_GROUPS);gs.sort();
  for(var gi=0;gi<gs.length;gi++){
    var g=gs[gi],files=CORE_GROUPS[g].filter(function(p){return !q||p.toLowerCase().indexOf(q)>=0;});
    if(!files.length)continue;
    shown+=files.length;
    h+='<div class="coreGrp"><div class="sec">'+esc(g)+'<i></i><em>'+files.length+' 个</em></div><div class="card" style="padding:6px 12px">';
    for(var i=0;i<Math.min(files.length,60);i++){
      h+='<div class="coreFile">'+esc(files[i])+'</div>';
    }
    if(files.length>60)h+='<div class="hint" style="padding:6px 0">… 还有 '+(files.length-60)+' 个，导出清单可看全部</div>';
    h+='</div></div>';
  }
  if(!shown)h+='<div class="empty">'+ic('info')+'<b>没有匹配文件</b><p>换个关键词试试。</p></div>';
  h+='<div class="note warn">'+ic('warn')+'<div>上游工程含大量 jadx 还原的混淆类与厂商脚本，仅用于公开资料研究。本应用为独立实现，不复用其反编译产物、不沿用其签名密钥、不使用原包名 com.omarea.vtools，也不冒充官方新版本。</div></div>';
  h+='<div class="btnRow"><button class="btn pri" onclick="copyStr(coreText())">复制清单</button>'
   +'<button class="btn" onclick="dlSave(\'上游核心清单\',coreText(),\'txt\')">导出清单</button>'
   +'<button class="btn" onclick="go(\'#/ecosystem\')">开源生态</button></div></div>';
  $('view').innerHTML=h;
}

'''
pages = (pages.replace("__TWEAKS__", jsq(TWEAKS))
              .replace("__ECO__", jsq(ECO))
              .replace("__CORE_GROUPS__", jsq(GROUPS)))
rep("/* ================= 启动 ================= */", pages + "/* ================= 启动 ================= */")

open(P, "w", encoding="utf-8").write(t)
print("PAGES15 | tweaks:", "function renderTweaks()" in t,
      "| ecosystem:", "function renderEcosystem()" in t,
      "| upstream:", "function renderUpstream()" in t,
      "| core files:", len(CORE), "| groups:", len(GROUPS), "| eco:", len(ECO))
