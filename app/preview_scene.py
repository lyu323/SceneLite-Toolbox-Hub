#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SceneLite 预览桩：生成截图 + 全页路由自检 + 交互冒烟。"""
import json
import os
import re
import subprocess

ROOT = "/data/workspace/scene_lite"
OUT = os.path.join(ROOT, "out")
HTML = open(os.path.join(ROOT, "assets", "index.html"), encoding="utf-8").read()
BASE = ["chromium", "--headless=new", "--no-sandbox", "--disable-gpu",
        "--disable-dev-shm-usage", "--hide-scrollbars", "--window-size=420,1150",
        "--force-device-scale-factor=1"]

SOC = """PLATFORM=mt6989
HARDWARE=mt6989
BOARD=k6989v1_64
MTK=MT6989
BOOTHW=mt6989
ABI=arm64-v8a
REL=14
SDK=34
MODEL=V2324HA
BRAND=vivo"""

CPU = """===POLICIES===
POLICY=/sys/devices/system/cpu/cpufreq/policy0
CORES=0-3
CUR=2200000
MIN=500000
MAX=2600000
HARDMAX=3250000
GOV=schedutil
AVGOV=performance schedutil
AVGFREQ=500000 900000 1300000 1800000 2200000 2600000 3250000
POLICY=/sys/devices/system/cpu/cpufreq/policy4
CORES=4-6
CUR=1800000
MIN=500000
MAX=2400000
HARDMAX=3000000
GOV=schedutil
AVGOV=performance schedutil
AVGFREQ=500000 1000000 1500000 2000000 2400000 3000000
POLICY=/sys/devices/system/cpu/cpufreq/policy7
CORES=7
CUR=2600000
MIN=600000
MAX=3300000
HARDMAX=3400000
GOV=schedutil
AVGOV=performance schedutil
AVGFREQ=600000 1200000 1800000 2400000 3000000 3400000
===CORE_LIST===
CORE=cpu0|2200000|500000|2600000|3250000|schedutil|1|500000 900000 1300000 1800000 2200000 2600000 3250000
CORE=cpu1|2200000|500000|2600000|3250000|schedutil|1|500000 900000 1300000 1800000 2200000 2600000 3250000
CORE=cpu2|1800000|500000|2600000|3250000|schedutil|1|500000 900000 1300000 1800000 2200000 2600000 3250000
CORE=cpu3|1300000|500000|2600000|3250000|schedutil|1|500000 900000 1300000 1800000 2200000 2600000 3250000
CORE=cpu4|1800000|500000|2400000|3000000|schedutil|1|500000 1000000 1500000 2000000 2400000 3000000
CORE=cpu5|1800000|500000|2400000|3000000|schedutil|1|500000 1000000 1500000 2000000 2400000 3000000
CORE=cpu6|1500000|500000|2400000|3000000|schedutil|1|500000 1000000 1500000 2000000 2400000 3000000
CORE=cpu7|2600000|600000|3300000|3400000|schedutil|1|600000 1200000 1800000 2400000 3000000 3400000
===ONLINE===
0-7
===CORES===
8"""

GPU = """===GPU===
GPU_PROP_PLATFORM=mt6989
GPU_PROP_HARDWARE=mt6989
GPU_PROP_MTK=MT6989
GPU_DEVFREQ_LIST=ged cpubw
GPU_KGSL_LIST=
===CURCAND===
CURCAND=/sys/class/kgsl/kgsl-3d0/devfreq/cur_freq|NO|
CURCAND=/sys/class/kgsl/kgsl-3d0/gpuclk|NO|
CURCAND=/sys/class/devfreq/ged/cur_freq|YES|850000000
CURCAND=/sys/class/devfreq/gpu/cur_freq|NO|
CURCAND=/sys/class/devfreq/mali/cur_freq|NO|
CURCAND=/sys/class/devfreq/g3d/cur_freq|NO|
CURCAND=/sys/class/devfreq/mali0/cur_freq|NO|
CURCAND=/proc/gpufreq/gpufreq_freq|NO|
CURCAND=/sys/kernel/gpufreq/cur_freq|NO|
CURCAND=/sys/module/ged/parameters/gpu_clock|NO|
CURCAND=/sys/class/misc/mali0/device/clock|NO|
===MAXCAND===
MAXCAND=/sys/class/kgsl/kgsl-3d0/devfreq/max_freq|NO|
MAXCAND=/sys/class/kgsl/kgsl-3d0/max_gpuclk|NO|
MAXCAND=/sys/class/devfreq/ged/max_freq|YES|1150000000
MAXCAND=/sys/class/devfreq/gpu/max_freq|NO|
MAXCAND=/sys/class/devfreq/mali/max_freq|NO|
MAXCAND=/sys/kernel/gpufreq/max_freq|NO|
===AVAIL===
GPU_AVAIL_GED=200000000 350000000 500000000 650000000 850000000 1000000000 1150000000
GPU_AVAIL_KGSL=
GPU_AVAIL_GPU=
===GPU_END==="""

THERMAL = """===THERMAL===
ZONE=cpu-0-0-usr|42000|/sys/class/thermal/thermal_zone0/temp
ZONE=cpu-4-4-usr|39500|/sys/class/thermal/thermal_zone4/temp
ZONE=gpu-0-0-usr|38500|/sys/class/thermal/thermal_zone12/temp
ZONE=battery|29500|/sys/class/thermal/thermal_zone24/temp
ZONE=skin-therm|35800|/sys/class/thermal/thermal_zone30/temp
BATTEMP=temp|295|/sys/class/power_supply/battery/temp
===THERMAL_END==="""

MEM = """MemTotal:        15728640 kB
MemFree:         3200000 kB
MemAvailable:    5400000 kB
Buffers:          256000 kB
Cached:          4200000 kB
SwapCached:            0 kB
SwapTotal:             0 kB
SwapFree:              0 kB
cpu  120000 2000 60000 900000 3000 0 0 0 0 0"""

BAT = """===BAT===
BAT_DUMPSYS_BEGIN
Current Battery Service state:
  AC powered: false
  USB powered: true
  level: 31
  voltage: 3850
  temperature: 295
  status: 2
  health: 2
  technology: Li-ion
BAT_DUMPSYS_END
===SUPPLY===
SUPPLY=battery
  type=Battery
  present=1
  capacity=31
  temp=295
  voltage_now=3850000
  current_now=-450000
  status=Charging
  health=Good
  technology=Li-ion
  charge_full=5000000
  cycle_count=128
SUPPLY=bms
  type=BMS
  present=1
  capacity=31
  temp=290
  voltage_now=3852000
SUPPLY=usb
  type=USB
  present=1
  voltage_now=5000000
===BAT_END==="""

FPS = "16666666\n" + "\n".join(
    "%d %d %d" % (59000000000 + i * 16666666,
                  59000000000 + (i + 1) * 16666666,
                  59000000000 + (i + 1) * 16666666)
    for i in range(60))

FREQ_OUT = '"PLATFORM=mt6989\\nHARDWARE=mt6989\\nBOARD=k6989v1_64\\nMTK=MT6989\\nBOOTHW=mt6989\\nABI=arm64-v8a\\nREL=14\\nSDK=34\\nMODEL=V2324HA\\nBRAND=vivo\\n===POLICIES===\\nPOLICY=/sys/devices/system/cpu/cpufreq/policy0\\nCORES=0-3\\nCUR=2200000\\nMIN=500000\\nMAX=2600000\\nHARDMAX=3250000\\nGOV=schedutil\\nAVGOV=performance schedutil\\nAVGFREQ=500000 900000 1300000 1800000 2200000 2600000 3250000\\nPOLICY=/sys/devices/system/cpu/cpufreq/policy4\\nCORES=4-6\\nCUR=1800000\\nMIN=500000\\nMAX=2400000\\nHARDMAX=3000000\\nGOV=schedutil\\nAVGOV=performance schedutil\\nAVGFREQ=500000 1000000 1500000 2000000 2400000 3000000\\nPOLICY=/sys/devices/system/cpu/cpufreq/policy7\\nCORES=7\\nCUR=2600000\\nMIN=600000\\nMAX=3300000\\nHARDMAX=3400000\\nGOV=schedutil\\nAVGOV=performance schedutil\\nAVGFREQ=600000 1200000 1800000 2400000 3000000 3400000\\n===CORE_LIST===\\nCORE=cpu0|2200000|500000|2600000|3250000|schedutil|1|500000 900000 1300000 1800000 2200000 2600000 3250000\\nCORE=cpu1|2200000|500000|2600000|3250000|schedutil|1|500000 900000 1300000 1800000 2200000 2600000 3250000\\nCORE=cpu2|1800000|500000|2600000|3250000|schedutil|1|500000 900000 1300000 1800000 2200000 2600000 3250000\\nCORE=cpu3|1300000|500000|2600000|3250000|schedutil|1|500000 900000 1300000 1800000 2200000 2600000 3250000\\nCORE=cpu4|1800000|500000|2400000|3000000|schedutil|1|500000 1000000 1500000 2000000 2400000 3000000\\nCORE=cpu5|1800000|500000|2400000|3000000|schedutil|1|500000 1000000 1500000 2000000 2400000 3000000\\nCORE=cpu6|1500000|500000|2400000|3000000|schedutil|1|500000 1000000 1500000 2000000 2400000 3000000\\nCORE=cpu7|2600000|600000|3300000|3400000|schedutil|1|600000 1200000 1800000 2400000 3000000 3400000\\n===ONLINE===\\n0-7\\n===CORES===\\n8\\n===GPU===\\nGPU_PROP_PLATFORM=mt6989\\nGPU_PROP_HARDWARE=mt6989\\nGPU_PROP_MTK=MT6989\\nGPU_DEVFREQ_LIST=ged soc:qcom,cpubw\\nGPU_KGSL_LIST=\\nGPU_CUR=850000000\\nGPU_MAX=1150000000\\nGPU_MIN=200000000\\nGPU_PATH=/sys/class/devfreq/ged/cur_freq\\nGPU_KIND=devfreq-ged\\nGPU_AVAIL=200000000 350000000 500000000 650000000 850000000 1000000000 1150000000\\nGPU_RAW=\\nGPU_CAND=/sys/class/kgsl/kgsl-3d0/gpuclk|NO|\\nGPU_CAND=/sys/class/kgsl/kgsl-3d0/devfreq/cur_freq|NO|\\nGPU_CAND=/sys/class/devfreq/ged/cur_freq|YES|850000000\\nGPU_CAND=/sys/class/devfreq/gpu/cur_freq|NO|\\nGPU_CAND=/sys/class/devfreq/mali/cur_freq|NO|\\nGPU_CAND=/proc/gpufreq/gpufreq_freq|NO|\\nGPU_CAND=/sys/kernel/gpufreq/cur_freq|NO|\\nGPU_CAND=/sys/module/ged/parameters/gpu_clock|NO|\\n===BAT===\\nBAT_DUMPSYS_BEGIN\\nCurrent Battery Service state:\\n  level: 31\\n  voltage: 3850\\n  temperature: 295\\n  status: 2\\n  health: 2\\n  technology: Li-ion\\nBAT_DUMPSYS_END\\nSUPPLY=battery\\n  type=Battery\\n  present=1\\n  capacity=31\\n  temp=295\\n  voltage_now=3850000\\n  current_now=-450000\\n  status=Charging\\n  health=Good\\n  technology=Li-ion\\n  charge_full=5000000\\n  cycle_count=128\\nSUPPLY=bms\\n  type=BMS\\n  present=1\\n  capacity=31\\n  temp=290\\n  voltage_now=3852000\\nSUPPLY=usb\\n  type=USB\\n  present=1\\n  voltage_now=5000000\\n===THERMAL===\\nZONE=cpu-0-0-usr|42000|/sys/class/thermal/thermal_zone0/temp\\nZONE=cpu-4-4-usr|39500|/sys/class/thermal/thermal_zone4/temp\\nZONE=gpu-0-0-usr|38500|/sys/class/thermal/thermal_zone12/temp\\nZONE=battery|29500|/sys/class/thermal/thermal_zone24/temp\\nZONE=skin-therm|35800|/sys/class/thermal/thermal_zone30/temp\\nBATTEMP=temp|295|/sys/class/power_supply/battery/temp\\n===MEM===\\nMemTotal:        15728640 kB\\nMemFree:         3200000 kB\\nMemAvailable:    5400000 kB\\nBuffers:          256000 kB\\nCached:          4200000 kB\\nSwapCached:            0 kB\\n===\\ncpu  120000 2000 60000 900000 3000 0 0 0 0 0"'
PROBE_OUT = '"PLATFORM=mt6989\\nHARDWARE=mt6989\\nBOARD=k6989v1_64\\nMTK=MT6989\\nBOOTHW=mt6989\\nABI=arm64-v8a\\nREL=14\\nSDK=34\\nMODEL=V2324HA\\nBRAND=vivo\\n===POLICIES===\\nPOLICY=/sys/devices/system/cpu/cpufreq/policy0\\nCORES=0-3\\nCUR=2200000\\nMIN=500000\\nMAX=2600000\\nHARDMAX=3250000\\nGOV=schedutil\\nAVGOV=performance schedutil\\nAVGFREQ=500000 900000 1300000 1800000 2200000 2600000 3250000\\nPOLICY=/sys/devices/system/cpu/cpufreq/policy4\\nCORES=4-6\\nCUR=1800000\\nMIN=500000\\nMAX=2400000\\nHARDMAX=3000000\\nGOV=schedutil\\nAVGOV=performance schedutil\\nAVGFREQ=500000 1000000 1500000 2000000 2400000 3000000\\nPOLICY=/sys/devices/system/cpu/cpufreq/policy7\\nCORES=7\\nCUR=2600000\\nMIN=600000\\nMAX=3300000\\nHARDMAX=3400000\\nGOV=schedutil\\nAVGOV=performance schedutil\\nAVGFREQ=600000 1200000 1800000 2400000 3000000 3400000\\n===CORE_LIST===\\nCORE=cpu0|2200000|500000|2600000|3250000|schedutil|1|500000 900000 1300000 1800000 2200000 2600000 3250000\\nCORE=cpu1|2200000|500000|2600000|3250000|schedutil|1|500000 900000 1300000 1800000 2200000 2600000 3250000\\nCORE=cpu2|1800000|500000|2600000|3250000|schedutil|1|500000 900000 1300000 1800000 2200000 2600000 3250000\\nCORE=cpu3|1300000|500000|2600000|3250000|schedutil|1|500000 900000 1300000 1800000 2200000 2600000 3250000\\nCORE=cpu4|1800000|500000|2400000|3000000|schedutil|1|500000 1000000 1500000 2000000 2400000 3000000\\nCORE=cpu5|1800000|500000|2400000|3000000|schedutil|1|500000 1000000 1500000 2000000 2400000 3000000\\nCORE=cpu6|1500000|500000|2400000|3000000|schedutil|1|500000 1000000 1500000 2000000 2400000 3000000\\nCORE=cpu7|2600000|600000|3300000|3400000|schedutil|1|600000 1200000 1800000 2400000 3000000 3400000\\n===ONLINE===\\n0-7\\n===CORES===\\n8\\n===GPU===\\nGPU_PROP_PLATFORM=mt6989\\nGPU_PROP_HARDWARE=mt6989\\nGPU_PROP_MTK=MT6989\\nGPU_DEVFREQ_LIST=ged soc:qcom,cpubw\\nGPU_KGSL_LIST=\\nGPU_CUR=850000000\\nGPU_MAX=1150000000\\nGPU_MIN=200000000\\nGPU_PATH=/sys/class/devfreq/ged/cur_freq\\nGPU_KIND=devfreq-ged\\nGPU_AVAIL=200000000 350000000 500000000 650000000 850000000 1000000000 1150000000\\nGPU_RAW=\\nGPU_CAND=/sys/class/kgsl/kgsl-3d0/gpuclk|NO|\\nGPU_CAND=/sys/class/kgsl/kgsl-3d0/devfreq/cur_freq|NO|\\nGPU_CAND=/sys/class/devfreq/ged/cur_freq|YES|850000000\\nGPU_CAND=/sys/class/devfreq/gpu/cur_freq|NO|\\nGPU_CAND=/sys/class/devfreq/mali/cur_freq|NO|\\nGPU_CAND=/proc/gpufreq/gpufreq_freq|NO|\\nGPU_CAND=/sys/kernel/gpufreq/cur_freq|NO|\\nGPU_CAND=/sys/module/ged/parameters/gpu_clock|NO|\\n===BAT===\\nBAT_DUMPSYS_BEGIN\\nCurrent Battery Service state:\\n  level: 31\\n  voltage: 3850\\n  temperature: 295\\n  status: 2\\n  health: 2\\n  technology: Li-ion\\nBAT_DUMPSYS_END\\nSUPPLY=battery\\n  type=Battery\\n  present=1\\n  capacity=31\\n  temp=295\\n  voltage_now=3850000\\n  current_now=-450000\\n  status=Charging\\n  health=Good\\n  technology=Li-ion\\n  charge_full=5000000\\n  cycle_count=128\\nSUPPLY=bms\\n  type=BMS\\n  present=1\\n  capacity=31\\n  temp=290\\n  voltage_now=3852000\\nSUPPLY=usb\\n  type=USB\\n  present=1\\n  voltage_now=5000000\\n===THERMAL===\\nZONE=cpu-0-0-usr|42000|/sys/class/thermal/thermal_zone0/temp\\nZONE=cpu-4-4-usr|39500|/sys/class/thermal/thermal_zone4/temp\\nZONE=gpu-0-0-usr|38500|/sys/class/thermal/thermal_zone12/temp\\nZONE=battery|29500|/sys/class/thermal/thermal_zone24/temp\\nZONE=skin-therm|35800|/sys/class/thermal/thermal_zone30/temp\\nBATTEMP=temp|295|/sys/class/power_supply/battery/temp\\n===MEM===\\nMemTotal:        15728640 kB\\nMemFree:         3200000 kB\\nMemAvailable:    5400000 kB\\nBuffers:          256000 kB\\nCached:          4200000 kB\\nSwapCached:            0 kB\\n===\\ncpu  120000 2000 60000 900000 3000 0 0 0 0 0\\n===PROBE_HEAD===\\nENGINE=2000\\nMODEL=V2324HA\\nPLATFORM=mt6989\\nHARDWARE=mt6989\\nMTK=MT6989\\nRELEASE=14\\n===CPU_NODES===\\nCPU_NODE=cpu0|2200000|1\\nCPU_NODE=cpu1|2200000|1\\nCPU_NODE=cpu7|2600000|1\\n===PROBE_END==="'
PROPS_ALL = """[ro.build.version.release]: [14]
[ro.build.version.sdk]: [34]
[ro.product.model]: [PixelLike Device]
[ro.product.manufacturer]: [Yuanbao]
[ro.board.platform]: [sm8550]
[ro.hardware]: [qcom]
[ro.boot.hardware]: [sm8550]
[ro.mediatek.platform]: []
[ro.product.cpu.abilist]: [arm64-v8a,armeabi-v7a,armeabi]
[ro.sf.lcd_density]: [440]
[ro.boot.verifiedbootstate]: [orange]
[ro.boot.flash.locked]: [0]
[net.dns1]: [192.168.1.1]
[persist.sys.locale]: [zh-CN]
[gsm.version.baseband]: [MPSS.HI.2.0.c1-00245]
[sys.boot_completed]: [1]
[dalvik.vm.heapsize]: [512m]"""

GFX = """Total frames rendered: 3842
Janky frames: 112 (2.91%)
50th percentile: 8ms
90th percentile: 16ms
95th percentile: 21ms
Number Missed Vsync: 24"""

PROPS = """[ro.board.platform]: [sm8550]
[ro.hardware]: [qcom]
[ro.boot.hardware]: [sm8550]
[ro.product.cpu.abilist]: [arm64-v8a,armeabi-v7a]
[ro.build.version.release]: [14]"""

NODES = """total 0
drwxr-xr-x 2 root root 0 2026-11-23 cpufreq
drwxr-xr-x 2 root root 0 2026-11-23 cpu0
drwxr-xr-x 2 root root 0 2026-11-23 cpu4
-rw-r--r-- 1 root root 4096 2026-11-23 online
-rw-r--r-- 1 root root 4096 2026-11-23 possible"""

ENV_MAP = [
    ("ro.build.version.release", "14 · 34"),
    ("ro.product.model", "PixelLike Device · Yuanbao"),
    ("ro.board.platform", "mt6989 · MT6989 · "),
    ("ro.product.cpu.abi", "arm64-v8a · arm64-v8a,armeabi-v7a"),
    ("/proc/version", "Linux version 5.15.123-android14 (clang 17.0.2)"),
    ("getenforce", "Enforcing"),
    ("command -v su", "uid=0(root) gid=0(root) · /data/adb/ksu/bin/su"),
    ("pm list packages", "me.weishu.kernelsu"),
    ("verifiedbootstate", "orange"),
    ("thermal_zone", "12"),
    ("policy", "3"),
    ("meminfo", "MemTotal 7659520 kB · MemAvailable 3210240 kB"),
]

MOCK = r"""
<script>
(function(){
  try{localStorage.setItem('scenelite_onboard','1');}catch(e){}
  if(location.hash==='#/history'){
    var __hn=0;var __hi=setInterval(function(){
      try{histSample();}catch(e){}
      if(++__hn>=5)clearInterval(__hi);
    },320);
  }
  if(location.hash==='#/diff'){
    setTimeout(function(){try{diffNow();}catch(e){}},300);
    setTimeout(function(){try{refreshAll(function(){try{renderDiff();}catch(e){}});}catch(e){}},700);
  }
  var SOC=__SOC__, CPU=__CPU__, GPU=__GPU__, THERMAL=__THERMAL__, MEM=__MEM__, BAT=__BAT__,
      GPUINFO=__GPUINFO__, SYS=__SYS__,
      FPS=__FPS__, GFX=__GFX__, PROPS=__PROPS__, NODES=__NODES__, ENV_MAP=__ENVMAP__;
  function outs(cmd){
    var c=String(cmd||'');
    if(window.__forceFail==='thermal'&&c.indexOf('===THERMAL===')>=0&&c.indexOf('BATTEMP=')>=0) return '';
    if(c.indexOf('===SYS===')>=0) return SYS;
    if(c.indexOf('===CURCAND===')>=0) return GPU+GPUINFO;
    if(c.indexOf('===SUPPLY===')>=0) return BAT;
    if(c.indexOf('BATTEMP=')>=0&&c.indexOf('===THERMAL===')>=0) return THERMAL;
    if(c.indexOf('for f in "')===0) return 'NODE=/sys/class/devfreq/ged/cur_freq|OK|850000000\nNODE=/sys/class/power_supply/battery/capacity|OK|31';
    if(c==='getprop') return __PROPSALL__;
    if(c.indexOf('echo PLATFORM=')===0) return SOC;
    if(c.indexOf('===POLICIES===')>=0) return CPU;
    if(c.indexOf('===VENDOR===')>=0) return GPU;
    if(c.indexOf('trip_point_')>=0) return '===ZONES===\nZONE=/sys/class/thermal/thermal_zone0\nTYPE=cpu-0-0-usr\nTEMP=42000\n  trip_point_0_temp=95000\n  trip_point_1_temp=105000\nZONE=/sys/class/thermal/thermal_zone12\nTYPE=gpu-0-0-usr\nTEMP=38500\n  trip_point_0_temp=90000\n===COOLING===\nDEV=cooling_device0 TYPE=cpu0 CUR=0 MAX=10\nDEV=cooling_device1 TYPE=gpu CUR=1 MAX=8';
    if(c.indexOf('wm size')>=0) return '===WM===\nPhysical size: 1080x2400\nPhysical density: 440\n===DISPLAY===\nDisplayDeviceInfo{"Built-in Screen": 1080 x 2400, 120.00 fps}\nrefreshRate=120.0\n===SETTINGS===\n128\n600000\n120.0\n===PROP===\n440\n';
    if(c.indexOf('/sys/class/thermal/thermal_zone*')>=0 && c.indexOf('echo')>=0) return THERMAL;
    if(c.indexOf('/proc/meminfo')>=0) return MEM;
    if(c.indexOf('dumpsys battery')>=0) return BAT;
    if(c.indexOf('SurfaceFlinger --latency')>=0) return FPS;
    if(c.indexOf('gfxinfo')>=0) return GFX;
    if(c.indexOf('getprop | grep')>=0) return PROPS;
    if(c.indexOf('ls -la')>=0) return NODES;
    if(c.indexOf('/proc/loadavg')>=0) return '0.42 0.51 0.48 1/1234 5678\ncpu  152340 8234 92120 1423000 3120 4500 2100 0 0 0';
    for(var i=0;i<ENV_MAP.length;i++) if(c.indexOf(ENV_MAP[i][0])>=0) return ENV_MAP[i][1];
    if(c.indexOf('scaling_governor')>=0 && c.indexOf('echo')>=0) return 'MODE=已提交';
    if(c.indexOf('SCENE=')>=0) return 'SCENE=已应用';
    return '（预览桩：该命令无模拟输出）\n'+c.slice(0,90);
  }
  var DL=[
    {name:'TBX_星野调度报告_20261123_120000.txt',size:6420,time:Date.now()-1800000,ext:'txt',path:'/storage/emulated/0/Download/星野调度/TBX_星野调度报告_20261123_120000.txt'},
    {name:'TBX_命令手册_20261122_201000.txt',size:4120,time:Date.now()-86400000,ext:'txt',path:'/storage/emulated/0/Download/星野调度/TBX_命令手册_20261122_201000.txt'}
  ];
  var ROOT={installed:true,binary:'/data/adb/ksu/bin/su',manager:'KernelSU',granted:true,uid:'0',enabled:true,engine:0,magisk:false,ksu:true,apatch:false,sui:false};
  var S_GRANT=false,S_PRIV=true,S_SYS=false,S_RATIONAL=false;
  function shJson(){
    return {installed:true,running:true,granted:S_GRANT,privEnabled:S_PRIV,version:13,uid:2000,preV11:false,
      systemGranted:S_GRANT&&S_SYS,rationale:S_RATIONAL,
      hint:!S_GRANT?'服务已运行，点击「申请授权」会弹出 Shizuku 的「始终允许 / 拒绝」对话框':
        (!S_SYS?'Shizuku 服务端已授权，但系统运行时权限未补齐':(S_PRIV?'已授权，可执行 ADB / Shell 级命令':'授权仍在，但本应用已停用特权'))};
  }
  var SENSORS=[
    {n:'BMI260 加速度计',v:'Bosch',t:1,r:0.0012,m:78.4,p:0.15},
    {n:'BMI260 陀螺仪',v:'Bosch',t:4,r:0.001,m:34.9,p:0.16},
    {n:'AKM 磁力计',v:'Asahi Kasei',t:2,r:0.15,m:4912,p:0.25},
    {n:'TMD2725 距离传感器',v:'ams AG',t:8,r:1,m:5,p:0.2},
    {n:'环境光传感器',v:'ams AG',t:5,r:1,m:100000,p:0.15},
    {n:'气压计',v:'Bosch',t:6,r:0.01,m:1100,p:0.3},
    {n:'计步器',v:'QCOM',t:19,r:1,m:100000,p:0.1},
    {n:'重力传感器',v:'QCOM',t:9,r:0.001,m:19.6,p:0.2}
  ];
  var WIFI=[
    {ssid:'Home_5G',bssid:'a4:5e:60:9c:12:34',level:-42,frequency:5180},
    {ssid:'CMCC-2.4G',bssid:'bc:46:99:01:ab:cd',level:-67,frequency:2437},
    {ssid:'Yuanbao_Guest',bssid:'00:1a:2b:3c:4d:5e',level:-73,frequency:2462},
    {ssid:'',bssid:'de:ad:be:ef:00:01',level:-81,frequency:5745}
  ];
  var BT=[
    {name:'Buds Pro',addr:'AC:12:88:09:33:21',type:2,bond:12},
    {name:'Mi Band 8',addr:'F8:33:1D:7C:90:AA',type:2,bond:12},
    {name:'Car Audio',addr:'00:1F:3B:55:6C:20',type:1,bond:12}
  ];
  var FILES={
    ok:true,root:'/storage/emulated/0',path:'/storage/emulated/0',parent:'/storage/emulated/0',
    truncated:false,total:8,items:[
      {n:'Download',p:'/storage/emulated/0/Download',d:1,s:4096,t:1763800000000},
      {n:'DCIM',p:'/storage/emulated/0/DCIM',d:1,s:4096,t:1763800000000},
      {n:'Pictures',p:'/storage/emulated/0/Pictures',d:1,s:4096,t:1763800000000},
      {n:'Documents',p:'/storage/emulated/0/Documents',d:1,s:4096,t:1763800000000},
      {n:'Android',p:'/storage/emulated/0/Android',d:1,s:4096,t:1763800000000},
      {n:'星野调度报告.txt',p:'/storage/emulated/0/星野调度报告.txt',d:0,s:6420,t:1763800000000},
      {n:'scene_backup.json',p:'/storage/emulated/0/scene_backup.json',d:0,s:2180,t:1763800000000},
      {n:'game.apk',p:'/storage/emulated/0/game.apk',d:0,s:184320000,t:1763800000000}
    ]};
  var BIG=[
    {n:'game.apk',p:'/storage/emulated/0/game.apk',s:184320000},
    {n:'4K_demo.mp4',p:'/storage/emulated/0/DCIM/4K_demo.mp4',s:96468992},
    {n:'system_backup.tar',p:'/storage/emulated/0/Documents/system_backup.tar',s:52428800},
    {n:'obb_cache.zip',p:'/storage/emulated/0/Android/obb/obb_cache.zip',s:31457280}
  ];
  var TYPES=[
    ['mp4',96468992,3],['apk',184320000,1],['jpg',18874368,42],['txt',6420,2],
    ['json',2180,1],['zip',31457280,1],['tar',52428800,1],['png',5242880,12]
  ];
  var SHORTCUT_ITEMS=[{id:'sc_0',label:'权限中心'},{id:'sc_1',label:'CPU 调度'},{id:'sc_2',label:'帧率监控'}];
  var APPS=[
    {n:'原神',p:'com.miHoYo.Yuanshen',v:'4.5.0',sys:0,frozen:0},
    {n:'王者荣耀',p:'com.tencent.tmgp.sgame',v:'9.3.1',sys:0,frozen:0},
    {n:'星野调度',p:'com.yuanbao.scenelite',v:'1.1.0',sys:0,frozen:0},
    {n:'KernelSU',p:'me.weishu.kernelsu',v:'1.0.2',sys:0,frozen:0},
    {n:'Shizuku',p:'moe.shizuku.privileged.api',v:'13.5.0',sys:0,frozen:0},
    {n:'相机',p:'com.android.camera2',v:'2.0',sys:1,frozen:0},
    {n:'设置',p:'com.android.settings',v:'14',sys:1,frozen:0},
    {n:'浏览器',p:'org.chromium.chrome',v:'120.0',sys:0,frozen:0},
    {n:'Bilibili',p:'tv.danmaku.bili',v:'7.6.0',sys:0,frozen:0}
  ];
  window.TB={
    state:function(){return JSON.stringify({ok:true,privEnabled:S_PRIV,shizuku:shJson(),root:ROOT,execMode:0,device:{},battery:{},mem:{},appCount:APPS.length,sensorCount:12});},
    shizukuState:function(){return JSON.stringify(shJson());},
    shizukuRefresh:function(){setTimeout(function(){
      window.__onShizukuAuth&&window.__onShizukuAuth(shJson());
      window.__onState&&window.__onState({root:ROOT,shizuku:shJson()});
    },60);},
    requestShizuku:function(){
      window.__onShizukuPrompt&&window.__onShizukuPrompt(true);
      S_GRANT=true;S_PRIV=true;S_SYS=true;S_RATIONAL=false;setTimeout(function(){
      window.__onShizukuAuth&&window.__onShizukuAuth(shJson());
      window.__onShizukuResult&&window.__onShizukuResult(true);
      window.__onState&&window.__onState({root:ROOT,shizuku:shJson()});
    },140);},
    requestShizukuSystem:function(){S_SYS=true;setTimeout(function(){
      window.__onShizukuAuth&&window.__onShizukuAuth(shJson());
    },90);},
    setThemeColor:function(c){window.__statusColor=c;},
    shizukuTest:function(id){setTimeout(function(){
      window.__onShizukuTest&&window.__onShizukuTest(id,
        {ok:true,mode:'shizuku',out:'uid=2000(shell) gid=2000(shell) groups=2000(shell)\nSHIZUKU_TEST_OK\n14',err:''});
    },120);},
    setPrivEnabled:function(b){S_PRIV=!!b;setTimeout(function(){
      window.__onShizukuAuth&&window.__onShizukuAuth(shJson());
    },60);},
    openShizukuManager:function(){window.__lastUrl='shizuku';},
    revokeSystemPermission:function(){S_GRANT=false;S_PRIV=false;S_SYS=false;setTimeout(function(){
      window.__onRevoke&&window.__onRevoke('rv',{ok:true});
      window.__onShizukuAuth&&window.__onShizukuAuth(shJson());
    },120);},
    apps:function(){return JSON.stringify(APPS);},
    openApp:function(p){window.__lastApp=p;},
    openSysSettings:function(a){window.__lastSettings=a;},
    rootState:function(){return JSON.stringify(ROOT);},
    execAs:function(cmd,mode,id){setTimeout(function(){
      window.__onExec&&window.__onExec(id,{ok:true,mode:mode||'app',cmd:cmd,out:outs(cmd),err:'',code:0});
    },55);},
    exec:function(cmd,id){this.execAs(cmd,'app',id);},
    requestRoot:function(id){setTimeout(function(){
      window.__onRoot&&window.__onRoot(id,Object.assign({},ROOT,{fresh:true}));
    },90);},
    rootProbe:function(id){setTimeout(function(){
      window.__onRoot&&window.__onRoot(id,Object.assign({},ROOT,{fresh:true,probed:true}));
    },70);},
    refresh:function(){setTimeout(function(){window.__onState&&window.__onState({root:ROOT});},80);},
    execMode:function(){return 0;},
    setExecMode:function(m){ROOT.engine=m;},
    setRootEnabled:function(b){ROOT.enabled=b;},
    toast:function(t){},
    copy:function(t){window.__lastCopy=t;},
    clipboard:function(){return window.__lastCopy||'';},
    share:function(t){},
    vibrate:function(){},
    openUrl:function(u){window.__lastUrl=u||'';},
    secEncode:function(s){return 'YB1:'+btoa(unescape(encodeURIComponent(s||'')));},
    secDecode:function(s){try{return decodeURIComponent(escape(atob(String(s||'').replace(/^YB1:/,''))));}catch(e){return '';}},
    saveDownload:function(name,text,ext,id){setTimeout(function(){
      var fn='TBX_'+String(name||'文件').replace(/[^\w\u4e00-\u9fa5.-]/g,'_')+'_20261123_120500.'+String(ext||'txt');
      DL.unshift({name:fn,size:(text||'').length,time:Date.now(),ext:ext||'txt',path:'/storage/emulated/0/Download/星野调度/'+fn});
      window.__onDownload&&window.__onDownload(id,{ok:true,name:fn,path:DL[0].path,size:DL[0].size});
    },120);},
    downloadUrl:function(url,name,id){setTimeout(function(){
      var fn='TBX_'+String(name||'下载文件')+'_20261123_120600.zip';
      DL.unshift({name:fn,size:2457600,time:Date.now(),ext:'zip',path:'/storage/emulated/0/Download/星野调度/'+fn});
      window.__onDownload&&window.__onDownload(id,{ok:true,name:fn,path:DL[0].path,size:DL[0].size});
    },200);},
    listDownloads:function(){return JSON.stringify({ok:true,dir:'/storage/emulated/0/Download/星野调度',files:DL.slice()});},
    deleteDownload:function(name){var n=DL.length;for(var i=0;i<DL.length;i++)if(DL[i].name===name){DL.splice(i,1);break;}return JSON.stringify({ok:DL.length<n});},
    shareDownload:function(){return '{"ok":true}';},
    openDownload:function(){return '{"ok":false,"err":"请到系统下载目录打开"}';},
    installApk:function(){return '{"ok":true}';},
    exportText:function(n,t,id){window.__onExportText&&window.__onExportText(id,{ok:true,path:'/storage/emulated/0/Download/星野调度/'+n+'.json'});},
    hwInfo:function(){return '{}';},procInfo:function(){return '{}';},
    sensors:function(){return JSON.stringify(SENSORS);},
    sensorSample:function(){return JSON.stringify({accelerometer:[0.12,0.03,9.81],gyroscope:[0.01,0.02,0.00],light:[342]});},
    levelStart:function(id){var n=0;window.__levelTimer=setInterval(function(){
      n++;window.__onLevel&&window.__onLevel(id,{x:Math.sin(n/6)*1.4,y:Math.cos(n/7)*1.1,z:9.8});
      if(n>400)clearInterval(window.__levelTimer);
    },80);},
    levelStop:function(){clearInterval(window.__levelTimer);},
    beep:function(){window.__beeped=true;},vibrate:function(){window.__vibrated=true;},
    keepAwake:function(b){window.__awake=b;},brightness:function(v){window.__brightness=v;},
    orientation:function(m){window.__orient=m;},
    quickNotice:function(a,b){window.__notice=[a,b];},clearNotice:function(){window.__notice=null;},
    networkInfo:function(){return JSON.stringify({locGranted:false,wifiEnabled:true,ssid:'Home_5G',
      bssid:'a4:5e:60:9c:12:34',rssi:-42,linkSpeed:866,ip:'192.168.1.23',frequency:5180,
      connType:'WIFI',simState:'ABSENT',airplane:false});},
    linkInfo:function(){return JSON.stringify({ip:'192.168.1.23',gw:'192.168.1.1',
      dns1:'192.168.1.1',dns2:'8.8.8.8',mask:'255.255.255.0',lease:3600,carrier:'',mcc:'',mnc:''});},
    wifiScan:function(){return JSON.stringify({ok:true,items:WIFI});},
    btDevices:function(){return JSON.stringify({ok:true,items:BT});},
    traffic:function(){return JSON.stringify({totalRx:2147483648,totalTx:536870912,
      mobileRx:104857600,mobileTx:33554432,wifiRx:2042626048,wifiTx:503316480,apps:[
      {n:'浏览器',rx:734003200},{n:'Bilibili',rx:429496729},{n:'应用商店',rx:157286400}]});},
    listFiles:function(p){
      var o=JSON.parse(JSON.stringify(FILES));
      if(p&&p!==o.root){o.path=p;o.parent=o.root;o.items=o.items.slice(0,3);o.total=3;}
      return JSON.stringify(o);},
    dirSize:function(p,id){setTimeout(function(){window.__onDirSize&&window.__onDirSize(id,536870912,1284);},120);},
    bigFiles:function(p,id){setTimeout(function(){window.__onBigFiles&&window.__onBigFiles(id,{ok:true,items:BIG});},140);},
    storageByType:function(p,id){setTimeout(function(){window.__onStorageTypes&&window.__onStorageTypes(id,
      {ok:true,path:p||FILES.root,files:1284,bytes:536870912,items:TYPES,other:1048576,groups:TYPES.length});},160);},
    pinShortcut:function(id,label,route){SHORTCUT_ITEMS.push({id:id,label:label});return true;},
    shortcutList:function(){return JSON.stringify({supported:true,items:SHORTCUT_ITEMS});},
    appDetail:function(pkg){return JSON.stringify({ok:true,n:'原神',p:pkg,v:'4.5.0',vc:450,
      targetSdk:34,minSdk:24,apk:'/data/app/~~abc/base.apk',size:184320000,sys:0,frozen:0,
      installer:'com.miui.packageinstaller',firstInstall:1760000000000,lastUpdate:1763800000000});},
    appPermStates:function(pkg){return JSON.stringify({ok:true,items:[
      {p:'android.permission.INTERNET',g:true},{p:'android.permission.CAMERA',g:false},
      {p:'android.permission.READ_PHONE_STATE',g:false},{p:'android.permission.VIBRATE',g:true},
      {p:'android.permission.ACCESS_FINE_LOCATION',g:true}]});},
    appSignature:function(pkg){return JSON.stringify({ok:true,installer:'com.miui.packageinstaller',
      sha256:'A1:B2:C3:D4:E5:F6:07:18:29:3A:4B:5C:6D:7E:8F:90',signatures:1});},
    permAudit:function(){return JSON.stringify({total:9,apps:9,perms:38,granted:21,
      groups:{'存储':3,'定位':2,'相机':1,'麦克风':1}});},
    appListCsv:function(){return '应用名,包名,版本,targetSdk,系统应用\n原神,com.miHoYo.Yuanshen,4.5.0,34,0\n';},
    appSettings:function(p){window.__lastApp=p;},
    hashText:function(s){return 'md5:'+String(s||'').length+':demo';},
    readText:function(){return '';},openApp:function(){},appSettings:function(){},
    openSysSettings:function(a){window.__lastSettings=a;}
  };
})();
</script>
"""
GPUINFO = '===GPUINFO===\nGPU_MODEL=Mali-G720-Immortalis MC12\nGPU_BUSY=0\nGPU_CLOCKMHZ=850\nGPU_FREQTABLE=200 350 500 650 850 1000 1150\nGPU_GOVERNOR=ged_dvfs\nGPU_TEMP=38500\nGPU_MINCLK=200\nGPU_MAXCLK=1150\nGPU_DEVFREQ_GOV=ged_dvfs\nGPU_UTIL=12\n===GPUINFO_END==='
SYS = '===SYS===\nSYS_REFRESH=120.0\nSYS_MINREFRESH=60.0\nSYS_ANIM=1.0\nSYS_TRANS=1.0\nSYS_DURATION=1.0\nSYS_BRIGHT=128\nSYS_TIMEOUT=600000\nSYS_POWER=mBatterySaver=false\nSYS_FIXEDPERF=0\nSYS_FREEZER=device_default\nSYS_ADAPTIVE=1\nSYS_DENSITY=Physical density: 440\nSYS_SIZE=Physical size: 1080x2400\nSYS_THERMAL=mCurrentThermalStatus=0\n===SYS_END==='
MOCK = (MOCK.replace("__GPUINFO__", json.dumps(GPUINFO, ensure_ascii=False))
        .replace("__SYS__", json.dumps(SYS, ensure_ascii=False))
        .replace("__FREQOUT__", FREQ_OUT)
        .replace("__PROBEOUT__", PROBE_OUT)
        .replace("__PROPSALL__", json.dumps(PROPS_ALL, ensure_ascii=False))
        .replace("__SOC__", json.dumps(SOC, ensure_ascii=False))
        .replace("__CPU__", json.dumps(CPU, ensure_ascii=False))
        .replace("__GPU__", json.dumps(GPU, ensure_ascii=False))
        .replace("__THERMAL__", json.dumps(THERMAL, ensure_ascii=False))
        .replace("__MEM__", json.dumps(MEM, ensure_ascii=False))
        .replace("__BAT__", json.dumps(BAT, ensure_ascii=False))
        .replace("__FPS__", json.dumps(FPS, ensure_ascii=False))
        .replace("__GFX__", json.dumps(GFX, ensure_ascii=False))
        .replace("__PROPS__", json.dumps(PROPS, ensure_ascii=False))
        .replace("__NODES__", json.dumps(NODES, ensure_ascii=False))
        .replace("__ENVMAP__", json.dumps(ENV_MAP, ensure_ascii=False)))

preview = HTML.replace("</body>", MOCK + "\n</body>")
open(os.path.join(OUT, "preview.html"), "w", encoding="utf-8").write(preview)
URL = "file://" + os.path.join(OUT, "preview.html")

SHOTS = [
    ("#/home", "/data/workspace/星野调度_概览.png"),
    ("#/tune", "/data/workspace/星野调度_调度.png"),
    ("#/monitor", "/data/workspace/星野调度_监控.png"),
    ("#/scene", "/data/workspace/星野调度_场景.png"),
    ("#/platform", "/data/workspace/星野调度_平台适配.png"),
    ("#/me", "/data/workspace/星野调度_我的.png"),
    ("#/shizuku", "/data/workspace/星野调度_Shizuku授权.png"),
    ("#/theme", "/data/workspace/星野调度_主题.png"),
    ("#/battery", "/data/workspace/星野调度_电池.png"),
    ("#/patrol", "/data/workspace/星野调度_巡检.png"),
    ("#/perm", "/data/workspace/星野调度_权限中心.png"),
    ("#/props", "/data/workspace/星野调度_系统属性.png"),
    ("#/network", "/data/workspace/星野调度_网络.png"),
    ("#/tools", "/data/workspace/星野调度_传感器工具.png"),
    ("#/files", "/data/workspace/星野调度_存储文件.png"),
    ("#/freqs", "/data/workspace/星野调度_全核频率.png"),
    ("#/probe", "/data/workspace/星野调度_节点探测.png"),
    ("#/diag", "/data/workspace/星野调度_采集诊断.png"),
    ("#/node", "/data/workspace/星野调度_节点读取.png"),
    ("#/history", "/data/workspace/星野调度_历史曲线.png"),
    ("#/tweaks", "/data/workspace/星野调度_性能配置.png"),
    ("#/ecosystem", "/data/workspace/星野调度_开源生态.png"),
    ("#/upstream", "/data/workspace/星野调度_上游核心.png"),
    ("#/perf", "/data/workspace/星野调度_体验设置.png"),
    ("#/diff", "/data/workspace/星野调度_采集对比.png"),
    ("#/tier", "/data/workspace/星野调度_权限档位.png"),
]
print("=== screenshots ===")
for h, p in SHOTS:
    r = subprocess.run(BASE + ["--virtual-time-budget=9000", "--screenshot=" + p, URL + h],
                       capture_output=True, text=True, timeout=140)
    print(h, "rc", r.returncode, os.path.getsize(p) if os.path.exists(p) else "MISSING")

# ---------------- 自检 ----------------
PAGES = ["#/home", "#/tune", "#/monitor", "#/scene", "#/me", "#/nodes", "#/term",
         "#/env", "#/platform", "#/cmdbook", "#/logs", "#/report", "#/about", "#/downloads",
         "#/shizuku", "#/bind", "#/battery", "#/load", "#/thermalpolicy", "#/display",
         "#/patrol", "#/theme",
         "#/perm", "#/props", "#/network", "#/tools", "#/shortcuts",
         "#/appinfo", "#/files", "#/freqs", "#/probe",
         "#/diag", "#/node", "#/history",
         "#/tweaks", "#/ecosystem", "#/upstream",
         "#/perf", "#/diff", "#/tier"]
CHECK = r"""
<script>
(function(){
  var P=__PAGES__, ERR=[];
  function safe(n,f){try{f();}catch(e){ERR.push(n+' -> '+e);}}
  function setErr(){document.documentElement.setAttribute('data-all',ERR.length?ERR.join(' | '):'none');
    document.documentElement.setAttribute('data-count',String(P.length));}
  window.onerror=function(m,s,l,c,e){ERR.push('window@'+l+':'+m);setErr();};

  window.__confirmCb=null;
  safe('routes',function(){
    for(var i=0;i<P.length;i++){
      try{location.hash=P[i];renderCurrent();
        var v=$('view').innerHTML;
        if(!v||v.length<80)ERR.push(P[i]+' empty view');
        if(v.indexOf('NaN')>=0)ERR.push(P[i]+' NaN');
        if(v.indexOf('undefined')>=0)ERR.push(P[i]+' undefined');
      }catch(e){ERR.push(P[i]+' -> '+e);}
    }
  });

  safe('home',function(){
    go('#/home');renderHome();
    if($('view').innerHTML.indexOf('性能模式')<0)ERR.push('home no modes');
    applyMode('balanced');
    if(window.__confirmCb){var f=window.__confirmCb;window.__confirmCb=null;f();}
    refreshAll();
  });
  safe('tune',function(){
    go('#/tune');renderTune();setTuneTab('cpu');setTuneTab('gpu');setTuneTab('thermal');
    setGovernor('performance');
    if(window.__confirmCb){var f=window.__confirmCb;window.__confirmCb=null;f();}
    sh(CMD.cpu,function(r){parseCpu(r.out);renderTune();});
  });
  safe('monitor',function(){
    go('#/monitor');renderMonitor();startMonitor();
    stopMonitor();
    sh(CMD.gfx,function(r){S.lastGfx=r.out||'';renderMonitor();});
  });
  safe('scene',function(){
    go('#/scene');renderScene();sceneNew();
    $('scN').value='原神高帧';$('scR').value='95';sceneSave();
    if(!S.scenes.length)ERR.push('scene not saved');
    applySceneById('sc_game');
    if(window.__confirmCb){var f=window.__confirmCb;window.__confirmCb=null;f();}
    sceneExport();closeSheet();sceneImport();$('scJson').value='{"scenes":[{"n":"导入测试","gov":"performance","ratio":0.9}]}';sceneImportDo();
    sceneCopy('sc_power');sceneDel(S.scenes[0].id);
  });
  safe('me',function(){
    go('#/me');renderMe();reqRoot();probeRoot();setMode(2);setMode(0);
  });
  safe('term',function(){
    go('#/term');renderTerm();$('termIn').value='cat /proc/version';termRun();termFill(3);
  });
  safe('env',function(){go('#/env');renderEnv();envRun();});
  safe('nodes',function(){
    go('#/nodes');renderNodes();nodePreset('/sys/devices/system/cpu/cpufreq');nodeUp();
  });
  safe('cmdbook',function(){go('#/cmdbook');renderCmdbook();dlSave('命令手册',cmdbookText(),'txt');});
  safe('logs',function(){go('#/logs');renderLogs();});
  safe('report',function(){go('#/report');renderReport();exportReport();});
  safe('about',function(){go('#/about');renderAbout();openLicense();closeSheet();});
  safe('downloads',function(){go('#/downloads');renderDownloads();dlRefresh();dlUrl();});
  safe('exports',function(){
    var txt=reportText();
    if(txt.indexOf('星野调度')<0)ERR.push('report bad');
    if(cmdbookText().indexOf('性能命令手册')<0)ERR.push('cmdbook text bad');
    if(envText().indexOf('环境自检报告')<0)ERR.push('env text bad');
    if(thermalText().indexOf('温度节点报告')<0)ERR.push('thermal text bad');
  });
  safe('shizuku',function(){
    go('#/shizuku');renderShizuku();
    if(shizukuOK())ERR.push('should be ungranted before request');
    reqShizuku();
    shizukuTest();closeSheet();
    shizukuRefresh();
    openShizuku();setPriv(false);setPriv(true);
    revokeShizuku();if(window.__confirmCb){var f=window.__confirmCb;window.__confirmCb=null;closeSheet();f();}
    reqShizuku();
  });
  safe('bind',function(){
    go('#/bind');renderBind();bindPick();bindFilter('原神');
    if($('bindScene'))$('bindScene').value='sc_game';
    bindAdd('com.miHoYo.Yuanshen','原神');
    if(!S.binds.length)ERR.push('bind not saved');
    bindApply(0);
    if(window.__confirmCb){var f=window.__confirmCb;window.__confirmCb=null;closeSheet();f();}
    bindExport();closeSheet();bindDel(0);
    bindPick();if($('bindScene'))$('bindScene').value='sc_balance';
    bindAdd('com.tencent.tmgp.sgame','王者荣耀');closeSheet();
  });
  safe('battery',function(){go('#/battery');renderBattery();batteryScan();});
  safe('load',function(){go('#/load');renderLoad();loadSample();loadBurst();});
  safe('thermalpolicy',function(){go('#/thermalpolicy');renderThermalPolicy();thermalPolicyScan();});
  safe('display',function(){go('#/display');renderDisplay();displayScan();openDisplaySettings();});
  safe('patrol',function(){go('#/patrol');renderPatrol();});
  safe('theme',function(){
    go('#/theme');renderTheme();themeSet('light');fontSet('large');fontSet('normal');themeSet('dark');
  });
  safe('perm',function(){
    go('#/perm');renderPerm();permPick('shizuku');permApply();permPick('root');permApply();
    permPick('basic');permApply();permToggleAuto();permToggleAuto();permRefresh();
    openOnboard(true);onboardPick('shizuku');closeSheet();
  });
  safe('props',function(){go('#/props');renderProps();propsScan();propsFilter('qcom');propsFav('ro.board.platform');propsExport();closeSheet();});
  safe('network',function(){go('#/network');renderNetwork();networkScan();});
  safe('tools',function(){
    go('#/tools');renderTools();sensorsScan();levelToggle();levelToggle();sensorSampleOnce();closeSheet();
    toolEnc();toolDec();
  });
  safe('shortcuts',function(){go('#/shortcuts');renderShortcuts();shortcutPin(0);shortcutRefresh();});
  safe('appinfo',function(){go('#/appinfo');renderAppInfo();appInfoFilter('原神');appInfoOpen('com.miHoYo.Yuanshen');closeSheet();appInfoAudit();closeSheet();appInfoExport();});
  safe('files',function(){
    go('#/files');renderFiles();filesGo('');filesSize();filesBig();filesTypes();
    if($('filePath'))$('filePath').value='/storage/emulated/0/Download';
    filesGo('/storage/emulated/0/Download');
    filesSize();filesBig();filesTypes();
  });
  safe('shizuku-v12',function(){
    go('#/shizuku');renderShizuku();
    reqShizuku();shizukuRefresh();shizukuTest();closeSheet();
    try{TB.requestShizukuSystem();}catch(e){}
    try{TB.setThemeColor('#0D1526');}catch(e){}
  });
  safe('theme-v12',function(){themeSet('light');themeSet('night');themeSet('dark');});
  safe('freqs',function(){
    go('#/freqs');refreshAll(function(){});freqSample();renderFreqs();
    freqToggle();freqSetInterval(1500);freqSetInterval(5000);freqSetInterval(2500);
    dlSave('x',freqCsv(),'csv');freqSnapshot();freqToggle();
  });
  safe('probe',function(){
    go('#/probe');renderProbe();probeScan();probeDiag();
    dlSave('x',probeDiag(),'txt');closeSheet();
  });
  safe('redetect',function(){reDetect();});
  safe('diag',function(){
    go('#/diag');renderDiag();diagText();dlSave('x',diagText(),'txt');
    diagExpand(0);closeSheet();diagRerun('gpu');closeSheet();
  });
  safe('node',function(){
    go('#/node');renderNode();nodeReadPreset('/sys/class/devfreq/ged/cur_freq');
    nodeRead();nodeRows();
    if(nodeSafe('/etc/passwd'))ERR.push('nodeSafe too loose');
    if(!nodeSafe('/sys/class/devfreq/ged/cur_freq'))ERR.push('nodeSafe too strict');
  });
  safe('history',function(){
    go('#/history');renderHistory();histSample();histToggle();histToggle();
    histLine('cpu',3500,'#6fa8ff');histCsv();histClear();
  });
  safe('tweaks',function(){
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
  safe('perf',function(){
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
  safe('tier',function(){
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
  safe('csv',function(){if(reportCsv().indexOf('项目,数值')<0)ERR.push('csv bad');
    if(networkText().indexOf('网络与连接')<0)ERR.push('network text bad');});
  safe('rootmgr',function(){openRootManager();});
  safe('final',function(){go('#/home');renderHome();renderChips();renderDock();});

  setTimeout(function(){
    try{
      go('#/home');renderHome();
      var h=$('view').innerHTML;
      if(h.indexOf('联发科')<0&&h.indexOf('高通')<0)ERR.push('soc vendor not parsed');
      if(h.indexOf('NaN')>=0)ERR.push('NaN in home after async');
      if(!S.cpu.policies.length)ERR.push('cpu policies empty');
      if(!S.thermal.length)ERR.push('thermal empty');
      if(!S.gpu.cur)ERR.push('gpu empty');
      if(!S.fps.length)ERR.push('fps sample empty after async');
      if(!(S.fpsNow>0))ERR.push('fpsNow not parsed');
      go('#/tune');setTuneTab('cpu');renderTune();
      if($('view').innerHTML.indexOf('policy')<0)ERR.push('tune policies missing');
      go('#/env');renderEnv();
      if(S.env.length<5)ERR.push('env too few');
      if(!shizukuOK())ERR.push('shizuku not granted after request');
      if(!S.binds.length)ERR.push('binds empty after smoke');
      if(!S.batDetail.level)ERR.push('battery detail empty');
      if(!S.display.size)ERR.push('display size empty');
      if(!S.thermalPolicy.length)ERR.push('thermal policy empty');
      if(!S.patrol.length)ERR.push('patrol empty');
      if(document.body.getAttribute('data-theme')!=='dark')ERR.push('theme not restored');
      if(!S.props.length)ERR.push('props empty');
      if(!S.sensors.length)ERR.push('sensors empty');
      if(!S.files.ok)ERR.push('files empty');
      if(!S.bigList.length)ERR.push('big files empty');
      if(!S.typeList.length)ERR.push('type list empty');
      if(!S.net.info||!Object.keys(S.net.info).length)ERR.push('network empty');
      if(!S.shortcutList.supported)ERR.push('shortcut list empty');
      if(!shizukuOK())ERR.push('shizuku lost after v12 smoke');
      if(S.gpu.curMhz!==850)ERR.push('gpu mhz wrong: '+S.gpu.curMhz);
      if(S.gpu.platform.indexOf('联发科')<0)ERR.push('gpu platform wrong: '+S.gpu.platform);
      if(S.bat.level!==31)ERR.push('battery level wrong: '+S.bat.level);
      if(Math.abs(S.bat.temp-29.5)>0.2)ERR.push('battery temp wrong: '+S.bat.temp);
      if(S.cpu.maxTemp!==42)ERR.push('max temp wrong: '+S.cpu.maxTemp);
      if(S.cores.length!==8)ERR.push('cores wrong: '+S.cores.length);
      if(S.cpu.policies.length!==3)ERR.push('policies wrong: '+S.cpu.policies.length);
      if(S.gpu.cands.length<8)ERR.push('gpu cands missing');
      if(!S.probeRaw)ERR.push('probe raw empty');
      if(freqSnapshot().indexOf('全核频率快照')<0)ERR.push('freq snapshot bad');
      if(freqCsv().indexOf('core,cpu0')<0)ERR.push('freq csv bad');
      if(probeDiag().indexOf('节点诊断')<0)ERR.push('probe diag bad');
      if(String(batLvStr())==='0%')ERR.push('bat still 0');
      if(String(gpuVal())==='0')ERR.push('gpu still 0');
      if((S.probeItems||[]).length!==7)ERR.push('probe items not 7: '+(S.probeItems||[]).length);
      if(S.gpu.model!=='Mali-G720-Immortalis MC12')ERR.push('gpu model wrong: '+S.gpu.model);
      if(S.gpu.busy!==0)ERR.push('gpu busy wrong: '+S.gpu.busy);
      if(S.gpu.governor!=='ged_dvfs')ERR.push('gpu governor wrong: '+S.gpu.governor);
      if(Math.abs(S.gpu.temp-38.5)>0.2)ERR.push('gpu temp wrong: '+S.gpu.temp);
      if(S.sys.refresh!=='120.0')ERR.push('sys refresh wrong: '+S.sys.refresh);
      if(CORE_TOTAL!==4380)ERR.push('core total wrong: '+CORE_TOTAL);
      if(tier()!==tierReal())ERR.push('tier not auto after smoke');
      if(!TIER_CAPS.filter(function(x){return x.t===2;}).length)ERR.push('shizuku caps missing');
      if(!TIER_CAPS.filter(function(x){return x.t===3;}).length)ERR.push('root caps missing');
      if((S.snapshots||[]).length<2)ERR.push('snapshots empty');
      if(!(S.collectCount>0))ERR.push('collect count zero');
      if(S.collectBusy)ERR.push('collect lock stuck');
      if(diffText().indexOf('CPU 平均频率')<0)ERR.push('diff fields missing');
      go('#/home');renderHome();
      if(!document.querySelector('[data-m="cpu"] .mv'))ERR.push('metric value node missing');
      var before=document.querySelector('[data-m="cpu"] .mv').textContent;
      S.cpu.avgFreq=2500000;softRefresh();
      var after=document.querySelector('[data-m="cpu"] .mv').textContent;
      if(before===after&&String(mhz(2500000))!==after)ERR.push('soft refresh did not patch value');
      if(!CORE_GROUPS||Object.keys(CORE_GROUPS).length<6)ERR.push('core groups empty');
      if(!ECO.length||!TWEAKS.length)ERR.push('eco/tweaks empty');
      if(coreText().indexOf('上游核心源码清单')<0)ERR.push('core text bad');
      if(ecoText().indexOf('开源生态调研')<0)ERR.push('eco text bad');
      if(diagText().indexOf('采集诊断')<0)ERR.push('diag text bad');
      if(!S.mem.total)ERR.push('mem lost after split');
      if((S.gpu.path||'').indexOf('ged')<0)ERR.push('gpu path wrong: '+S.gpu.path);
      if(memUsedStr()==='0 B')ERR.push('mem still 0 B');
      // 容错：模拟某一段 FAIL，其余段数据必须仍然保留
      var savedItems=S.probeItems, savedHist=S.freqHist;
      S.probeItems=[{k:'thermal',label:'温度热区',ok:false,mode:'root',code:1,ms:12,len:0,err:'simulated',head:'',out:''}];
      go('#/diag');renderDiag();
      if($('view').innerHTML.indexOf('FAIL')<0)ERR.push('diag fail card missing');
      if(!S.cpu.policies.length||!S.gpu.cur||!S.mem.total||!S.bat.level||!S.sys.refresh)ERR.push('tolerance: other segments lost');
      S.probeItems=savedItems;S.freqHist=savedHist;
    }catch(e){ERR.push('async -> '+e);}
    setErr();
  },3000);
  setErr();
})();
</script>
""".replace("__PAGES__", json.dumps(PAGES, ensure_ascii=False))

open(os.path.join(OUT, "check.html"), "w", encoding="utf-8").write(
    preview.replace("</body>", CHECK + "\n</body>"))

r = subprocess.run(
    ["chromium", "--headless=new", "--no-sandbox", "--disable-gpu",
     "--disable-dev-shm-usage", "--virtual-time-budget=16000", "--dump-dom",
     "file://" + os.path.join(OUT, "check.html") + "#/home"],
    capture_output=True, text=True, timeout=320)
s = r.stdout
m1 = re.search(r'data-all="([^"]*)"', s)
m2 = re.search(r'data-count="([^"]*)"', s)
print("=== self-check ===")
print("PAGES:", len(PAGES), "| checked:", m2.group(1) if m2 else "?")
print("ALL ERR:", m1.group(1) if m1 else "no result")
print("rendered:", 'class="dock"' in s or "dock" in s)
