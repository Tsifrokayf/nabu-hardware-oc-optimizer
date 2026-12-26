#!/system/bin/sh
# Xiaomi Pad 5 (nabu / SM8150-AC) Extreme Hardware & 120Hz Optimizer v1.0.0
until [ "$(getprop sys.boot_completed)" = "1" ]; do
  sleep 2
done
sleep 10

w() {
  [ -e "$1" ] && echo "$2" > "$1" 2>/dev/null
}

# 1. Per-cluster CPU tuning (SM8150-AC hardware domains: Little 0-3, Big 4-6, Prime 7)
w /sys/module/msm_performance/parameters/cpu_max_freq "0:1785600 1:1785600 2:1785600 3:1785600 4:2419200 5:2419200 6:2419200 7:2956800"
w /sys/devices/system/cpu/cpufreq/policy0/scaling_max_freq 1785600
w /sys/devices/system/cpu/cpufreq/policy0/scaling_min_freq 1036800
w /sys/devices/system/cpu/cpufreq/policy4/scaling_max_freq 2419200
w /sys/devices/system/cpu/cpufreq/policy4/scaling_min_freq 1171200
w /sys/devices/system/cpu/cpufreq/policy7/scaling_max_freq 2956800
w /sys/devices/system/cpu/cpufreq/policy7/scaling_min_freq 1286400

for p in 0 4 7; do
  w /sys/devices/system/cpu/cpufreq/policy${p}/scaling_governor schedutil
  w /sys/devices/system/cpu/cpufreq/policy${p}/schedutil/up_rate_limit_us 500
done

# Aggressive WALT scheduler & foreground app priority (always set downmigrate before upmigrate)
w /proc/sys/kernel/sched_downmigrate "55 55"
w /proc/sys/kernel/sched_upmigrate "75 75"
w /proc/sys/kernel/sched_group_downmigrate 65
w /proc/sys/kernel/sched_group_upmigrate 85
w /proc/sys/kernel/sched_min_task_util_for_boost 25
w /proc/sys/kernel/sched_min_task_util_for_colocation 20
w /proc/sys/kernel/sched_boost_top_app 1
w /dev/cpuctl/top-app/cpu.shares 20480
w /sys/module/cpu_boost/parameters/input_boost_freq "0:1478400 4:1804800 7:0"
w /sys/module/cpu_boost/parameters/input_boost_ms 120

# 2. RAM (LPDDR4X 2092 MHz / 7980) + LLCC (1000 MHz / 15258) + L3 Cache (1612.8 MHz) max performance
w /sys/class/devfreq/soc:qcom,cpu-llcc-ddr-bw/max_freq 7980
w /sys/class/devfreq/soc:qcom,cpu-llcc-ddr-bw/min_freq 3879
w /sys/class/devfreq/soc:qcom,cpu-llcc-ddr-bw/bw_hwmon/io_percent 95
w /sys/class/devfreq/soc:qcom,cpu-llcc-ddr-bw/bw_hwmon/down_thres 10
w /sys/class/devfreq/soc:qcom,cpu-llcc-ddr-bw/bw_hwmon/guard_band_mbps 300
w /sys/class/devfreq/soc:qcom,cpu-llcc-ddr-bw/bw_hwmon/hyst_length 25
w /sys/class/devfreq/soc:qcom,cpu-llcc-ddr-bw/bw_hwmon/idle_mbps 3879

w /sys/class/devfreq/soc:qcom,cpu-cpu-llcc-bw/max_freq 15258
w /sys/class/devfreq/soc:qcom,cpu-cpu-llcc-bw/min_freq 7110
w /sys/class/devfreq/soc:qcom,cpu-cpu-llcc-bw/bw_hwmon/io_percent 85
w /sys/class/devfreq/soc:qcom,cpu-cpu-llcc-bw/bw_hwmon/down_thres 10
w /sys/class/devfreq/soc:qcom,cpu-cpu-llcc-bw/bw_hwmon/guard_band_mbps 300
w /sys/class/devfreq/soc:qcom,cpu-cpu-llcc-bw/bw_hwmon/hyst_length 25

w /sys/class/devfreq/soc:qcom,gpubw/max_freq 7980
w /sys/class/devfreq/soc:qcom,gpubw/min_freq 2929

# Per-cluster L3 Cache (1612.8 MHz) & memory latency floors
w /sys/class/devfreq/soc:qcom,cpu0-cpu-l3-lat/max_freq 1612800000
w /sys/class/devfreq/soc:qcom,cpu0-cpu-l3-lat/min_freq 902400000
w /sys/class/devfreq/soc:qcom,cpu4-cpu-l3-lat/max_freq 1612800000
w /sys/class/devfreq/soc:qcom,cpu4-cpu-l3-lat/min_freq 1075200000
w /sys/class/devfreq/soc:qcom,cpu7-cpu-l3-lat/max_freq 1612800000
w /sys/class/devfreq/soc:qcom,cpu7-cpu-l3-lat/min_freq 1075200000

w /sys/class/devfreq/soc:qcom,cpu0-cpu-llcc-lat/max_freq 15258
w /sys/class/devfreq/soc:qcom,cpu0-cpu-llcc-lat/min_freq 4577
w /sys/class/devfreq/soc:qcom,cpu4-cpu-llcc-lat/max_freq 15258
w /sys/class/devfreq/soc:qcom,cpu4-cpu-llcc-lat/min_freq 7110

w /sys/class/devfreq/soc:qcom,cpu0-llcc-ddr-lat/max_freq 7980
w /sys/class/devfreq/soc:qcom,cpu0-llcc-ddr-lat/min_freq 2929
w /sys/class/devfreq/soc:qcom,cpu4-llcc-ddr-lat/max_freq 7980
w /sys/class/devfreq/soc:qcom,cpu4-llcc-ddr-lat/min_freq 3879
w /sys/class/devfreq/soc:qcom,cpu4-cpu-ddr-latfloor/max_freq 7980
w /sys/class/devfreq/soc:qcom,cpu4-cpu-ddr-latfloor/min_freq 3879

# 3. GPU KGSL & Thermal Headroom (692 MHz OC + 95C GPU soft-step, 125C emergency intact)
w /sys/class/kgsl/kgsl-3d0/throttling 0
w /sys/class/kgsl/kgsl-3d0/bus_split 0
w /sys/class/kgsl/kgsl-3d0/idle_timer 150
w /sys/class/kgsl/kgsl-3d0/max_pwrlevel 0
w /sys/class/kgsl/kgsl-3d0/thermal_pwrlevel 0
w /sys/class/kgsl/kgsl-3d0/gpu_llc_slice_enable 1
w /sys/class/kgsl/kgsl-3d0/gpuhtw_llc_slice_enable 1
w /sys/class/thermal/thermal_zone32/trip_point_0_temp 95000
w /sys/class/thermal/thermal_message/sconfig 10

# 4. UFS 3.1 Storage Hardware Max Speed (disable clock gating & 1ms hibern8, lock max bus BW)
w /sys/devices/platform/soc/1d84000.ufshc/clkgate_enable 0
w /sys/devices/platform/soc/1d84000.ufshc/auto_hibern8 0
w /sys/devices/platform/soc/1d84000.ufshc/max_bus_bw 1
w /sys/devices/platform/soc/1d84000.ufshc/rpm_lvl 0

for b in /sys/block/sd*; do
  w "$b/queue/scheduler" noop
  w "$b/queue/iostats" 0
  w "$b/queue/add_random" 0
  w "$b/queue/rq_affinity" 2
  w "$b/queue/nr_requests" 256
  w "$b/queue/read_ahead_kb" 256
done
for b in /sys/block/dm-*; do
  w "$b/queue/iostats" 0
  w "$b/queue/read_ahead_kb" 256
done
w /sys/fs/f2fs/dm-46/discard_granularity 1
w /sys/fs/f2fs/dm-46/cp_interval 600

# 5. VM / Memory tuning
w /proc/sys/vm/swappiness 60
w /proc/sys/vm/vfs_cache_pressure 50
w /proc/sys/vm/dirty_ratio 25
w /proc/sys/vm/dirty_background_ratio 5
w /proc/sys/vm/page-cluster 0
w /proc/sys/vm/stat_interval 10
w /proc/sys/vm/min_free_kbytes 65536
w /proc/sys/vm/extra_free_kbytes 65536

# 6. Display 120Hz lock + disable background perfdebug monitor
settings put system min_refresh_rate 120.0 2>/dev/null
settings put system peak_refresh_rate 120.0 2>/dev/null
settings put secure user_refresh_rate 120 2>/dev/null
settings put secure miui_refresh_rate 120 2>/dev/null
/data/adb/ksu/bin/resetprop persist.sys.perfdebug.monitor.enable 0 2>/dev/null
