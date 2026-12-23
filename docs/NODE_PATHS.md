# 采集节点参考（本项目实际探测路径）

以下为 `app/` 内壳命令与前端解析实际使用的节点，按平台归类。
厂商内核差异很大，**读不到时显示「—」而不是 0**，请用 App 内「节点探测 / 节点读取」页核对。

## CPU
- `/sys/devices/system/cpu/cpufreq/policy*/{scaling_cur_freq,scaling_min_freq,scaling_max_freq,cpuinfo_max_freq,scaling_governor,scaling_available_governors,scaling_available_frequencies}`
- `/sys/devices/system/cpu/cpu[0-9]*/cpufreq/*`、`/sys/devices/system/cpu/online`

## GPU
- 高通 KGSL：`/sys/class/kgsl/kgsl-3d0/{gpuclk,max_gpuclk,devfreq/cur_freq,devfreq/max_freq,devfreq/available_frequencies}`
- 高通内核侧补充：`gpu_model`、`gpu_busy_percentage`、`clock_mhz`、`freq_table_mhz`、
  `min_clock_mhz`、`max_clock_mhz`、`devfreq/governor`、`temp`（milli-celsius）
- 联发科 / Mali / GED：`/sys/class/devfreq/{ged,gpu,mali,g3d,mali0}/cur_freq` 与 `max_freq`、
  `/proc/gpufreq/gpufreq_freq`、`/sys/kernel/gpufreq/cur_freq`、`/sys/module/ged/parameters/gpu_clock`
- 平台判定只用 `ro.board.platform` / `ro.hardware` / `ro.mediatek.platform`，不根据命令输出里的字面标签猜测。

## 电池 / 温度
- `dumpsys battery` 与 `/sys/class/power_supply/*/{capacity,temp,temperature,voltage_now,current_now,status,health,technology,charge_full,cycle_count}`
- `/sys/class/thermal/thermal_zone*/{type,temp}`；温度单位自适应（1/1000 °C、1/10 °C）

## 单位自适应
`toMhz()` 兼容 Hz / kHz / MHz；`toCelsius()` 兼容毫摄氏度与 1/10 °C。
CPU sysfs 通常是 kHz，GPU devfreq 常是 Hz，因此不能写死除数。

## 系统级状态（Shizuku 可调）
`settings get/put global|system`、`cmd power set-mode`、`dumpsys thermalservice`、
`wm size` / `wm density`。这些是系统设置写入，不是 sysfs 调频节点，Shizuku 通常即可执行。
