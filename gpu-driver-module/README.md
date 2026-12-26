# Adreno 640 Hybrid GPU Driver v2.0 (`nabu`, HyperOS 3 / Android 16)

Готовый бинарный KernelSU/Magisk ZIP (`adreno640-v819-turnip-v32-vulkan1.4-nabu-v2.0.zip`, ~61 МБ) прикреплён в разделе **Releases**, чтобы не раздувать Git-историю бинарниками.

## Что внутри
- **OpenGL ES 3.2:** Qualcomm Adreno `V@0819.0.2 (08/04/25)`, компилятор `E031.50.02.00` (32 + 64 bit) + **OpenCL 3.0**.
- **Vulkan (64-bit `/vendor/lib64/hw/vulkan.adreno.so`):** **Mesa Turnip V32** (`Mesa 26.3.0-devel`, `Turnip Adreno (TM) 640 (v32)`) — **Vulkan 1.3.363 device / 1.4.0 instance, 194 расширения** (в стоке было Vulkan 1.1.128 / 81 расширение).
- **Системные feature-манифесты:** `android.hardware.vulkan.version-1_3.xml` (`4206592`) и `android.hardware.vulkan.version-1_4.xml` (`4210688`).

## Ключевые фиксы совместимости для HyperOS 3 (`nabu`)
1. **Фикс прозрачности и блюра (шторка уведомлений, папки, виджеты):**
   - **Не** выставлять `ro.zygote.disable_gl_preload=1` — это свойство пропускает `zygote_preload_graphics()` в `libhwui.so`, из-за чего не инициализируется `MiBlurBlendUtils::initShaders()` (`mInitedShaders is false`).
   - В модуле сохранён стоковый **`libC2D2.so`** (32 + 64 bit), так как `libC2D2.so` из `v819.0.2` убрал поддержку Adreno 640 (`gpu_id=5 is not supported`).
2. **Фикс зависимостей VNDK 30:**
   - Исключён `libadreno_app_profiles.so` (требовал отсутствующий на `nabu` `vendor.qti.qspmhal@1.0.so`) — используется стоковый.
3. **SELinux:** `customize.sh` выставляет точные стоковые контексты (`same_process_hal_file`, `vendor_hal_file`, `vendor_configs_file`, `vendor_file`) и очищает кэш шейдеров при установке.
