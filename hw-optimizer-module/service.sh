#!/system/bin/sh
# Xiaomi Pad 5 (nabu / SM8150-AC) Universal Hardware & 120Hz Optimizer v1.1.0
# Compatible with MIUI 13/14, HyperOS 1/2/3, LineageOS, PixelOS, crDroid, Evolution X, AOSP (Android 11-16)
# Compatible with KernelSU, Magisk, and APatch

until [ "$(getprop sys.boot_completed)" = "1" ]; do
  sleep 2
done
sleep 10

w() {
  [ -e "$1" ] && echo "$2" > "$1" 2>/dev/null
}

find_resetprop() {
  for bin in "$(command -v resetprop 2>/dev/null)" \
             /data/adb/ksu/bin/resetprop \
             /data/adb/ap/bin/resetprop \
             /sbin/resetprop \
             /debug_ramdisk/resetprop; do
    [ -n "$bin" ] && [ -x "$bin" ] && echo "$bin" && return 0
  done
  return 1
}

# Pick closest available frequency >= target (so custom kernels with different freq tables never reject)
pick_freq() {
  avail_file="$1"
  target="$2"
  if [ -r "$avail_file" ]; then
    chosen=""
    for f in $(cat "$avail_file" 2>/dev/null); do
      if [ "$f" -ge "$target" ] 2>/dev/null; then
        if [ -z "$chosen" ] || [ "$f" -lt "$chosen" ]; then
          chosen="$f"
        fi
      fi
    done
    [ -n "$chosen" ] && echo "$chosen" && return 0
  fi
  echo "$target"
}

# 1. Per-cluster CPU tuning (SM8150-AC domains: Little 0-3, Big 4-6, Prime 7)
# Respects custom OC kernels (never lowers cpuinfo_max_freq)
MAX0="$(cat /sys/devices/system/cpu/cpufreq/policy0/cpuinfo_max_freq 2>/dev/null || echo 1785600)"
MAX4="$(cat /sys/devices/system/cpu/cpufreq/policy4/cpuinfo_max_freq 2>/dev/null || echo 2419200)"
MAX7="$(cat /sys/devices/system/cpu/cpufreq/policy7/cpuinfo_max_freq 2>/dev/null || echo 2956800)"

w /sys/module/msm_performance/parameters/cpu_max_freq "0:${MAX0} 1:${MAX0} 2:${MAX0} 3:${MAX0} 4:${MAX4} 5:${MAX4} 6:${MAX4} 7:${MAX7}"
w /sys/devices/system/cpu/cpufreq/policy0/scaling_max_freq "$MAX0"
w /sys/devices/system/cpu/cpufreq/policy4/scaling_max_freq "$MAX4"
w /sys/devices/system/cpu/cpufreq/policy7/scaling_max_freq "$MAX7"

w /sys/devices/system/cpu/cpufreq/policy0/scaling_min_freq "$(pick_freq /sys/devices/system/cpu/cpufreq/policy0/scaling_available_frequencies 1036800)"
w /sys/devices/system/cpu/cpufreq/policy4/scaling_min_freq "$(pick_freq /sys/devices/system/cpu/cpufreq/policy4/scaling_available_frequencies 1171200)"
w /sys/devices/system/cpu/cpufreq/policy7/scaling_min_freq "$(pick_freq /sys/devices/system/cpu/cpufreq/policy7/scaling_available_frequencies 1286400)"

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

# 3. GPU KGSL & Dynamic Thermal Headroom (works across any kernel's thermal_zone numbering)
w /sys/class/kgsl/kgsl-3d0/throttling 0
w /sys/class/kgsl/kgsl-3d0/bus_split 0
w /sys/class/kgsl/kgsl-3d0/idle_timer 150
w /sys/class/kgsl/kgsl-3d0/max_pwrlevel 0
w /sys/class/kgsl/kgsl-3d0/thermal_pwrlevel 0
w /sys/class/kgsl/kgsl-3d0/gpu_llc_slice_enable 1
w /sys/class/kgsl/kgsl-3d0/gpuhtw_llc_slice_enable 1

for tz in /sys/class/thermal/thermal_zone*; do
  [ -r "$tz/type" ] || continue
  case "$(cat "$tz/type" 2>/dev/null)" in
    gpuss-max-step|gpu-max-step)
      w "$tz/trip_point_0_temp" 95000
      ;;
  esac
done
# MIUI / HyperOS performance thermal profile (safely skipped on AOSP/LineageOS if node absent)
w /sys/class/thermal/thermal_message/sconfig 10

# 4. UFS 3.1 Storage Hardware Max Speed (disable clock gating & 1ms hibern8, lock max bus BW)
for ufs in /sys/devices/platform/soc/1d84000.ufshc /sys/bus/platform/devices/1d84000.ufshc; do
  if [ -d "$ufs" ]; then
    w "$ufs/clkgate_enable" 0
    w "$ufs/auto_hibern8" 0
    w "$ufs/max_bus_bw" 1
    w "$ufs/rpm_lvl" 0
    break
  fi
done

for b in /sys/block/sd*; do
  [ -d "$b/queue" ] || continue
  if grep -q "noop" "$b/queue/scheduler" 2>/dev/null; then
    w "$b/queue/scheduler" noop
  elif grep -q "none" "$b/queue/scheduler" 2>/dev/null; then
    w "$b/queue/scheduler" none
  fi
  w "$b/queue/iostats" 0
  w "$b/queue/add_random" 0
  w "$b/queue/rq_affinity" 2
  w "$b/queue/nr_requests" 256
  w "$b/queue/read_ahead_kb" 256
done
for b in /sys/block/dm-*; do
  [ -d "$b/queue" ] || continue
  w "$b/queue/iostats" 0
  w "$b/queue/read_ahead_kb" 256
done

# Dynamically tune all mounted F2FS userdata partitions (no hardcoded dm-46)
for f2fs in /sys/fs/f2fs/*; do
  [ -d "$f2fs" ] || continue
  w "$f2fs/discard_granularity" 1
  w "$f2fs/cp_interval" 600
done

# 5. VM / Memory tuning
w /proc/sys/vm/swappiness 60
w /proc/sys/vm/vfs_cache_pressure 50
w /proc/sys/vm/dirty_ratio 25
w /proc/sys/vm/dirty_background_ratio 5
w /proc/sys/vm/page-cluster 0
w /proc/sys/vm/stat_interval 10
w /proc/sys/vm/min_free_kbytes 65536
w /proc/sys/vm/extra_free_kbytes 65536

# 6. Universal 120Hz Display Lock (AOSP + LineageOS + MIUI + HyperOS)
settings put system min_refresh_rate 120.0 2>/dev/null
settings put system peak_refresh_rate 120.0 2>/dev/null
settings put secure user_refresh_rate 120 2>/dev/null
if [ -n "$(getprop ro.miui.ui.version.name 2>/dev/null)" ]; then
  settings put secure miui_refresh_rate 120 2>/dev/null
  RP="$(find_resetprop 2>/dev/null || true)"
  [ -n "$RP" ] && "$RP" persist.sys.perfdebug.monitor.enable 0 2>/dev/null
fi
