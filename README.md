# Xiaomi Pad 5 (`nabu`) — Hardware Overclock, Optimization, GPU Drivers & 120Hz Lock

Комплексный набор оптимизаций и разгона железа для **Xiaomi Pad 5 (`nabu`, Snapdragon 860 / SM8150-AC, Adreno 640)** под **HyperOS 3 / Android 16** (KernelSU / Magisk).

> Аудиомодуль вынесен в отдельный независимый репозиторий: [nabu-hires-audio](https://github.com/Tsifrokayf/nabu-hires-audio) — оба модуля ставятся вместе без единого конфликта файлов и свойств.

## Состав репозитория

| Компонент | Папка / Файл | Что даёт |
| --- | --- | --- |
| **Hardware & 120Hz Optimizer** | [`hw-optimizer-module/`](hw-optimizer-module/) | KernelSU/Magisk модуль для CPU/WALT, ОЗУ/LLCC/L3, UFS 3.1, KGSL/термолимитов и фиксации 120 Гц |
| **GPU 692 MHz OC + Undervolt** | [`gpu-oc-692mhz/`](gpu-oc-692mhz/) | Универсальный DTB-патчер `vendor_boot` (v3) + точный дифф `sm8150_v2_gpu_oc692_uv.patch` |
| **GPU Hybrid Driver v2.0** | [`gpu-driver-module/`](gpu-driver-module/) + **Releases** | OpenGL ES 3.2 `V@0819.0.2` + OpenCL 3.0 + **Mesa Turnip V32 Vulkan 1.3.363 / 1.4.0** (194 расширения) с фиксом блюра HyperOS 3 |

---

## 1. Оптимизация CPU, RAM, L3, UFS 3.1 и дисплея (`nabu_hw_optimizer`)

- **CPU по кластерам (SM8150-AC):**
  - Little (`policy0`, ядра 0–3): `1036.8 – 1785.6 МГц`
  - Big (`policy4`, ядра 4–6): `1171.2 – 2419.2 МГц`
  - Prime (`policy7`, ядро 7): `1286.4 – 2956.8 МГц`
  - `schedutil` (`up_rate_limit_us = 500`), агрессивный WALT (`sched_downmigrate = 55 55`, `sched_upmigrate = 75 75`, `sched_boost_top_app = 1`, `top-app/cpu.shares = 20480`), `input_boost` `1478.4 / 1804.8 МГц (120 мс)`.
- **RAM (LPDDR4X 2092 МГц) + LLCC + L3 Cache:**
  - `cpu-llcc-ddr-bw`: `3879 – 7980`, `io_percent = 95`, `guard_band_mbps = 300`, `idle_mbps = 3879`
  - `cpu-cpu-llcc-bw`: `7110 – 15258`, `gpubw`: `2929 – 7980`
  - L3 Cache по кластерам: `902.4 / 1075.2 – 1612.8 МГц`
  - VM: `swappiness = 60`, `vfs_cache_pressure = 50`, `min/extra_free_kbytes = 65536`.
- **UFS 3.1 (ПЗУ):**
  - Отключены `clkgate_enable = 0`, `auto_hibern8 = 0`, `rpm_lvl = 0`, включён `max_bus_bw = 1`.
  - Планировщик `noop`, `rq_affinity = 2`, `nr_requests = 256`, `read_ahead_kb = 256`, `iostats = 0`.
  - Проверенный прирост последовательного чтения: с **~738 МБ/с** до **842–950 МБ/с**.
- **GPU KGSL & термолимиты:**
  - `throttling = 0`, `bus_split = 0`, `idle_timer = 150`, `gpu_llc_slice_enable = 1`, `gpuhtw_llc_slice_enable = 1`.
  - Мягкий порог GPU (`thermal_zone32`, `gpuss-max-step`) поднят до **95 °C** (аварийная отсечка **125 °C** не тронута), `sconfig = 10`.
- **Дисплей 120 Гц:**
  - Зафиксировано **120 Гц** везде (`min/peak/user/miui_refresh_rate = 120`, `game_default_frame_rate_override = 120`, `primary_idle_refresh_rate = 120,120:528`).
  - Включён аппаратный `3D LUT` HDR/WCG tonemap (`vendor.display.disable_ui_3d_tonemap = 0`).

---

## 2. Аппаратный разгон GPU Adreno 640 до 692 МГц + Андервольт (`gpu-oc-692mhz/`)

Патчит таблицу частот и напряжений `DTB` (`SM8150 v2`, `qcom,speed-bin = 1`) внутри `vendor_boot`:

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

### Как пропатчить свой `vendor_boot`
```bash
# 1. Снять бэкап текущего vendor_boot с планшета (обязательно!)
SLOT=$(adb shell getprop ro.boot.slot_suffix | tr -d '\r')
adb shell "su -c 'dd if=/dev/block/by-name/vendor_boot${SLOT} of=/sdcard/vendor_boot_stock.img'"
adb pull /sdcard/vendor_boot_stock.img .

# 2. Пропатчить через скрипт (нужен dtc: brew install dtc / apt install device-tree-compiler)
python3 gpu-oc-692mhz/patch_vendor_boot_oc692.py vendor_boot_stock.img vendor_boot_oc692.img

# 3. Прошить через fastboot (при разблокированном загрузчике и отключённой verity/vbmeta)
fastboot flash "vendor_boot${SLOT}" vendor_boot_oc692.img
fastboot reboot
```

> **Внимание:** всегда храни `vendor_boot_stock.img` для мгновенного отката через `fastboot flash vendor_boot_a vendor_boot_stock.img`.

---

## 3. Гибридный GPU-драйвер: Adreno GLES `V@0819.0.2` + Mesa Turnip V32 Vulkan 1.4 (`gpu-driver-module/`)

- **OpenGL ES 3.2:** `V@0819.0.2 (08/04/25)`, OpenCL 3.0.
- **Vulkan:** **Mesa Turnip V32** (`Vulkan 1.3.363` device / `1.4.0` instance, **194 расширения** вместо стоковых 1.1.128 / 81).
- **Безопасность HyperOS 3:** сохранён стоковый `libC2D2.so` (без ошибок `gpu_id=5`), не отключается `zygote_preload_graphics` — блюр и прозрачность шторки работают на 100%, 0 SELinux AVC.

---

## Установка

1. Скачай готовые ZIP-архивы из раздела **Releases**:
   - `nabu-hw-optimizer-v1.0.0.zip` — оптимизатор железа и 120 Гц (можно также собрать самому через `./build.sh`).
   - `adreno640-v819-turnip-v32-vulkan1.4-nabu-v2.0.zip` — гибридный GPU-драйвер.
2. Установи оба модуля в **KernelSU** или **Magisk** и перезагрузи планшет.
3. При желании примени аппаратный разгон GPU до 692 МГц через `gpu-oc-692mhz/patch_vendor_boot_oc692.py`.

## Откат
- Модули `nabu_hw_optimizer` и `adreno640_v819_nabu` удаляются в 1 клик в KernelSU / Magisk.
- Разгон GPU откатывается прошивкой сохранённого `vendor_boot_stock.img` через `fastboot`.
