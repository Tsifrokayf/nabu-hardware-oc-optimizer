ui_print "===================================================="
ui_print " Xiaomi Pad 5 (nabu) Universal Hardware Optimizer   "
ui_print " CPU/WALT + RAM/LLCC/L3 + UFS 3.1 + GPU + 120Hz     "
ui_print " Universal: MIUI / HyperOS / LineageOS / AOSP       "
ui_print "===================================================="
set_perm_recursive "$MODPATH" 0 0 0755 0644
set_perm "$MODPATH/service.sh" 0 0 0755
ui_print "- Installed! Applies automatically on every boot."
