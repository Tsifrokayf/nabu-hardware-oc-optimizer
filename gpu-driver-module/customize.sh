ui_print "===================================================="
ui_print " Adreno 640 Hybrid GPU Driver v2.0 for nabu         "
ui_print " GLES v819.0.2 + Mesa Turnip V32 Vulkan 1.4.335     "
ui_print "===================================================="

ln -sf egl/libEGL_adreno.so "$MODPATH/system/vendor/lib64/libEGL_adreno.so"
ln -sf egl/libGLESv2_adreno.so "$MODPATH/system/vendor/lib64/libGLESv2_adreno.so"
ln -sf egl/libEGL_adreno.so "$MODPATH/system/vendor/lib/libEGL_adreno.so"
ln -sf egl/libGLESv2_adreno.so "$MODPATH/system/vendor/lib/libGLESv2_adreno.so"

# Strict stock-matched SELinux contexts
set_perm_recursive "$MODPATH/system/vendor" 0 0 0755 0644 u:object_r:same_process_hal_file:s0
chcon u:object_r:vendor_file:s0   "$MODPATH/system/vendor"   "$MODPATH/system/vendor/lib64"   "$MODPATH/system/vendor/lib"   "$MODPATH/system/vendor/etc" 2>/dev/null
chcon u:object_r:same_process_hal_file:s0   "$MODPATH/system/vendor/lib64/egl"   "$MODPATH/system/vendor/lib/egl" 2>/dev/null
chcon u:object_r:vendor_hal_file:s0   "$MODPATH/system/vendor/lib64/hw"   "$MODPATH/system/vendor/lib/hw" 2>/dev/null
chcon -R u:object_r:vendor_configs_file:s0 "$MODPATH/system/vendor/etc/permissions" 2>/dev/null
chcon -h u:object_r:same_process_hal_file:s0   "$MODPATH/system/vendor/lib64/libEGL_adreno.so"   "$MODPATH/system/vendor/lib64/libGLESv2_adreno.so"   "$MODPATH/system/vendor/lib/libEGL_adreno.so"   "$MODPATH/system/vendor/lib/libGLESv2_adreno.so" 2>/dev/null

ui_print "- Clearing stale GPU shader caches..."
find /data/user_de -type f -name "*shader*" -delete 2>/dev/null
find /data/data -path "*/code_cache/*" -type f -name "*shader*" -delete 2>/dev/null
rm -rf /data/misc/gpu/* 2>/dev/null
ui_print "- Done!"
