# Xiaomi Pad 5 (`nabu`) — Universal Hardware Overclock, Optimization & 120Hz Lock

Универсальный набор оптимизаций и аппаратного разгона для **Xiaomi Pad 5 (`nabu`, Snapdragon 860 / SM8150-AC)** под **все прошивки** (MIUI 13/14, HyperOS 1/2/3, LineageOS, PixelOS, crDroid, Evolution X, ArrowOS, Paranoid Android — **Android 11–16**), совместим с **KernelSU, Magisk и APatch**.

> Другие независимые репозитории для `nabu` (ставятся вместе без конфликтов):
> - Гибридные GPU-драйверы (GLES v819.0.2 + Mesa Turnip V32 Vulkan 1.4): [nabu-adreno640-drivers](https://github.com/Tsifrokayf/nabu-adreno640-drivers)
> - Hi-Res звук (32-bit/384 кГц, 256-tap FIR, LDAC 990 kbps): [nabu-hires-audio](https://github.com/Tsifrokayf/nabu-hires-audio)

## Состав репозитория

| Компонент | Папка | Что делает |
| --- | --- | --- |
| **Hardware & 120Hz Optimizer** | [`hw-optimizer-module/`](hw-optimizer-module/) | Универсальный KernelSU / Magisk / APatch модуль: CPU/WALT, RAM/LLCC/L3, UFS 3.1, KGSL + термолимиты, VM, фиксация 120 Гц |
| **GPU 692 MHz OC + Undervolt** | [`gpu-oc-692mhz/`](gpu-oc-692mhz/) | Универсальный DTB-патчер (поддерживает `vendor_boot` v3/v4, `boot.img` v2 и сырой `dtb` из любых прошивок и AnyKernel3-ядер) + точный дифф |

---

## 1. Оптимизатор железа и 120 Гц (`nabu_hw_optimizer` v1.1.0)

Все пути и узлы определяются динамически под текущую прошивку и ядро:
- **CPU по кластерам (SM8150-AC):**
  - Не занижает частоты на кастомных разогнанных ядрах (читает `cpuinfo_max_freq` динамически), поднимает минимальные пороги до ближайших доступных `1036.8 / 1171.2 / 1286.4 МГц` (Little 0–3 / Big 4–6 / Prime 7).
  - `schedutil` (`up_rate_limit_us = 500`), агрессивный WALT (`sched_downmigrate = 55 55`, `sched_upmigrate = 75 75`, `sched_boost_top_app = 1`, `top-app/cpu.shares = 20480`), `input_boost` `1478.4 / 1804.8 МГц (120 мс)`.
- **RAM (LPDDR4X 2092 МГц) + LLCC + L3 Cache:**
  - `cpu-llcc-ddr-bw`: `3879 – 7980`, `io_percent = 95`, `guard_band_mbps = 300`, `idle_mbps = 3879`
  - `cpu-cpu-llcc-bw`: `7110 – 15258`, `gpubw`: `2929 – 7980`
  - L3 Cache по кластерам: `902.4 / 1075.2 – 1612.8 МГц`
  - VM: `swappiness = 60`, `vfs_cache_pressure = 50`, `min/extra_free_kbytes = 65536`.
- **UFS 3.1 (ПЗУ):**
  - Отключены `clkgate_enable = 0`, `auto_hibern8 = 0`, `rpm_lvl = 0`, включён `max_bus_bw = 1`.
  - Автовыбор `noop` / `none` под версию ядра, `rq_affinity = 2`, `nr_requests = 256`, `read_ahead_kb = 256`, `iostats = 0`, динамический тюнинг всех F2FS-разделов (`/sys/fs/f2fs/*`).
  - Реальный прирост последовательного чтения: с **~738 МБ/с** до **842–950 МБ/с**.
- **GPU KGSL и термолимиты:**
  - `throttling = 0`, `bus_split = 0`, `idle_timer = 150`, `gpu_llc_slice_enable = 1`, `gpuhtw_llc_slice_enable = 1`.
  - Автопоиск `gpuss-max-step` / `gpu-max-step` среди всех `thermal_zone*` → мягкий порог **95 °C** (аварийная отсечка **125 °C** не тронута); `sconfig = 10` применяется на MIUI/HyperOS, если узел существует.
- **Дисплей 120 Гц:**
  - Зафиксировано **120 Гц** на AOSP, LineageOS, MIUI и HyperOS (`min/peak/user_refresh_rate = 120`, `game_default_frame_rate_override = 120`, `primary_idle_refresh_rate = 120,120:528`, `miui_refresh_rate = 120` на MIUI/HyperOS) + аппаратный `3D LUT` tonemap.

---

## 2. Аппаратный разгон GPU Adreno 640 до 692 МГц + Андервольт (`gpu-oc-692mhz/`)

Скрипт [`patch_gpu_oc692.py`](gpu-oc-692mhz/patch_gpu_oc692.py) автоматически определяет формат образа и патчит таблицу `SM8150-AC v2` (`qcom,speed-bin = 1`):
- **`vendor_boot.img` (v3 / v4)** — HyperOS 1/2/3, GKI-порты, новые AOSP/LineageOS;
- **`boot.img` (v2)** — MIUI 13/14, LineageOS, PixelOS, crDroid, ArrowOS с DTB внутри `boot.img`;
- **Сырой `dtb` / `dtb.img`** — отдельный раздел `dtb` или кастомные ядра (AnyKernel3).

| Шаг | Частота GPU | RPMh Voltage Corner | Шина (`bus-freq`) |
| --- | --- | --- | --- |
| 0 | **692 МГц (OC)** | `321 (0x141, NOM_L1)` | `11` (макс.) |
| 1 | 675 МГц | `257 (0x101)` (−1 ступень UV) | `11` |
| 2 | 585 МГц | `225 (0xe1)` (−1 ступень UV) | `10` |
| 3 | 499.2 МГц | `193 (0xc1)` (−1 ступень UV) | `9` |
| 4 | 427 МГц | `129 (0x81)` (−1 ступень UV) | `6` |
| 5 | 345 МГц | `81 (0x51)` (−1 ступень UV) | `4` |
| 6 | 257 МГц | `65 (0x41)` | `3` |
| 7 | **150 МГц (Idle)** | `49 (0x31, MIN_SVS)` | `2` |

### Как пропатчить свой образ (под любую прошивку)
```bash
# 1. Определи, где лежит DTB на твоей прошивке (vendor_boot или boot) и сними бэкап:
SLOT=$(adb shell getprop ro.boot.slot_suffix | tr -d '\r')
# Для HyperOS / новых AOSP с vendor_boot:
adb shell "su -c 'dd if=/dev/block/by-name/vendor_boot${SLOT} of=/sdcard/stock.img'"
# (или для MIUI 13/14 / AOSP с boot.img v2 — замени vendor_boot на boot)
adb pull /sdcard/stock.img .

# 2. Пропатчь образ (нужен dtc: brew install dtc / apt install device-tree-compiler)
python3 gpu-oc-692mhz/patch_gpu_oc692.py stock.img patched_oc692.img

# 3. Прошей через fastboot (при разблокированном загрузчике и отключённой verity/vbmeta)
fastboot flash "vendor_boot${SLOT}" patched_oc692.img   # или boot${SLOT} для boot v2
fastboot reboot
```

## Установка оптимизатора
1. Скачай `nabu-hw-optimizer-v1.1.0.zip` из раздела **Releases** (или собери через `./build.sh`).
2. Установи через **KernelSU**, **Magisk** или **APatch** и перезагрузи планшет.

## Откат
- Модуль `nabu_hw_optimizer` удаляется в 1 клик в KernelSU / Magisk / APatch.
- Разгон GPU откатывается прошивкой сохранённого `stock.img` через `fastboot`.
