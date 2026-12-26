#!/usr/bin/env python3
"""
Universal Adreno 640 692 MHz OC + Undervolt DTB Patcher for Xiaomi Pad 5 (nabu / SM8150-AC)

Works across ALL ROMs and image layouts on nabu:
  - vendor_boot.img (v3 / v4, VNDRBOOT) — HyperOS 1/2/3, GKI-style ports, newer AOSP/LineageOS
  - boot.img (v2, ANDROID!)             — MIUI 13/14, LineageOS, PixelOS, crDroid, ArrowOS
  - Raw dtb / dtb.img / single .dtb     — standalone dtb partition & AnyKernel3 custom kernels

Applies to SM8150-AC v2 speed-bin 1:
  - 692 MHz GPU Overclock (NOM_L1 = 321 / 0x141, max bus index 11)
  - -1 RPMh voltage corner undervolt across 675..345 MHz
  - 150 MHz deep idle frequency (MIN_SVS = 49 / 0x31)

Requirements:
  - dtc (Device Tree Compiler: `brew install dtc` or `apt install device-tree-compiler`)

Usage:
  python3 patch_gpu_oc692.py <input_image_or_dtb> <output_image_or_dtb>
"""

import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

FDT_MAGIC = b"\xd0\x0d\xfe\xed"

NEW_PWRLEVELS_1 = """\t\t\t\tqcom,gpu-pwrlevels-1 {
\t\t\t\t\t#address-cells = <0x1>;
\t\t\t\t\t#size-cells = <0x0>;
\t\t\t\t\tqcom,speed-bin = <0x1>;
\t\t\t\t\tqcom,initial-pwrlevel = <0x6>;

\t\t\t\t\tqcom,gpu-pwrlevel@0 {
\t\t\t\t\t\treg = <0x0>;
\t\t\t\t\t\tqcom,gpu-freq = <0x293f1500>;
\t\t\t\t\t\tqcom,bus-freq = <0xb>;
\t\t\t\t\t\tqcom,bus-min = <0xb>;
\t\t\t\t\t\tqcom,bus-max = <0xb>;
\t\t\t\t\t};

\t\t\t\t\tqcom,gpu-pwrlevel@1 {
\t\t\t\t\t\treg = <0x1>;
\t\t\t\t\t\tqcom,gpu-freq = <0x283baec0>;
\t\t\t\t\t\tqcom,bus-freq = <0xb>;
\t\t\t\t\t\tqcom,bus-min = <0xa>;
\t\t\t\t\t\tqcom,bus-max = <0xb>;
\t\t\t\t\t};

\t\t\t\t\tqcom,gpu-pwrlevel@2 {
\t\t\t\t\t\treg = <0x2>;
\t\t\t\t\t\tqcom,gpu-freq = <0x22de6440>;
\t\t\t\t\t\tqcom,bus-freq = <0xa>;
\t\t\t\t\t\tqcom,bus-min = <0x9>;
\t\t\t\t\t\tqcom,bus-max = <0xb>;
\t\t\t\t\t};

\t\t\t\t\tqcom,gpu-pwrlevel@3 {
\t\t\t\t\t\treg = <0x3>;
\t\t\t\t\t\tqcom,gpu-freq = <0x1dc13000>;
\t\t\t\t\t\tqcom,bus-freq = <0x9>;
\t\t\t\t\t\tqcom,bus-min = <0x8>;
\t\t\t\t\t\tqcom,bus-max = <0xb>;
\t\t\t\t\t};

\t\t\t\t\tqcom,gpu-pwrlevel@4 {
\t\t\t\t\t\treg = <0x4>;
\t\t\t\t\t\tqcom,gpu-freq = <0x197380c0>;
\t\t\t\t\t\tqcom,bus-freq = <0x6>;
\t\t\t\t\t\tqcom,bus-min = <0x5>;
\t\t\t\t\t\tqcom,bus-max = <0x9>;
\t\t\t\t\t};

\t\t\t\t\tqcom,gpu-pwrlevel@5 {
\t\t\t\t\t\treg = <0x5>;
\t\t\t\t\t\tqcom,gpu-freq = <0x14904840>;
\t\t\t\t\t\tqcom,bus-freq = <0x4>;
\t\t\t\t\t\tqcom,bus-min = <0x3>;
\t\t\t\t\t\tqcom,bus-max = <0x5>;
\t\t\t\t\t};

\t\t\t\t\tqcom,gpu-pwrlevel@6 {
\t\t\t\t\t\treg = <0x6>;
\t\t\t\t\t\tqcom,gpu-freq = <0xf518240>;
\t\t\t\t\t\tqcom,bus-freq = <0x3>;
\t\t\t\t\t\tqcom,bus-min = <0x2>;
\t\t\t\t\t\tqcom,bus-max = <0x4>;
\t\t\t\t\t};

\t\t\t\t\tqcom,gpu-pwrlevel@7 {
\t\t\t\t\t\treg = <0x7>;
\t\t\t\t\t\tqcom,gpu-freq = <0x8f0d180>;
\t\t\t\t\t\tqcom,bus-freq = <0x2>;
\t\t\t\t\t\tqcom,bus-min = <0x1>;
\t\t\t\t\t\tqcom,bus-max = <0x3>;
\t\t\t\t\t};

\t\t\t\t\tqcom,gpu-pwrlevel@8 {
\t\t\t\t\t\treg = <0x8>;
\t\t\t\t\t\tqcom,gpu-freq = <0x0>;
\t\t\t\t\t\tqcom,bus-freq = <0x0>;
\t\t\t\t\t\tqcom,bus-min = <0x0>;
\t\t\t\t\t\tqcom,bus-max = <0x0>;
\t\t\t\t\t};
\t\t\t\t};"""

NEW_OPP_ENTRIES = """\t\t\topp-692000000 {
\t\t\t\topp-hz = <0x0 0x293f1500>;
\t\t\t\topp-microvolt = <0x141>;
\t\t\t};

\t\t\topp-675000000 {
\t\t\t\topp-hz = <0x0 0x283baec0>;
\t\t\t\topp-microvolt = <0x101>;
\t\t\t};

\t\t\topp-585000000 {
\t\t\t\topp-hz = <0x0 0x22de6440>;
\t\t\t\topp-microvolt = <0xe1>;
\t\t\t};

\t\t\topp-499200000 {
\t\t\t\topp-hz = <0x0 0x1dc13000>;
\t\t\t\topp-microvolt = <0xc1>;
\t\t\t};

\t\t\topp-427000000 {
\t\t\t\topp-hz = <0x0 0x197380c0>;
\t\t\t\topp-microvolt = <0x81>;
\t\t\t};

\t\t\topp-345000000 {
\t\t\t\topp-hz = <0x0 0x14904840>;
\t\t\t\topp-microvolt = <0x51>;
\t\t\t};

\t\t\topp-257000000 {
\t\t\t\topp-hz = <0x0 0xf518240>;
\t\t\t\topp-microvolt = <0x41>;
\t\t\t};

\t\t\topp-150000000 {
\t\t\t\topp-hz = <0x0 0x8f0d180>;
\t\t\t\topp-microvolt = <0x31>;
\t\t\t};"""


def align(val: int, page: int) -> int:
    return ((val + page - 1) // page) * page


def split_dtbs(blob: bytes):
    dtbs = []
    pos = 0
    while pos + 8 <= len(blob):
        if blob[pos : pos + 4] != FDT_MAGIC:
            break
        size = struct.unpack_from(">I", blob, pos + 4)[0]
        if size == 0 or pos + size > len(blob):
            raise ValueError(f"Corrupt FDT header at offset 0x{pos:x} (size={size})")
        dtbs.append(blob[pos : pos + size])
        pos += size
    return dtbs


def replace_node_block(text: str, node_header_pattern: str, replacement_fn):
    m = re.search(node_header_pattern, text)
    if not m:
        return None
    start = m.start()
    brace_start = text.index("{", m.start())
    depth = 0
    i = brace_start
    while i < len(text):
        ch = text[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = text.index(";", i) + 1
                return text[:start] + replacement_fn(text[start:end]) + text[end:]
        i += 1
    return None


def patch_dts_text(dts_text: str):
    if "opp-692000000 {" in dts_text:
        return "ALREADY_PATCHED"
    if "opp-675000000 {" not in dts_text:
        return None
    if not re.search(r"qcom,gpu-pwrlevels-1\s*\{", dts_text):
        return None

    step1 = replace_node_block(
        dts_text,
        r"[ \t]*qcom,gpu-pwrlevels-1\s*\{",
        lambda _old: NEW_PWRLEVELS_1,
    )
    if not step1:
        return None

    opp_pat = re.compile(
        r"[ \t]*opp-675000000\s*\{.*?opp-257000000\s*\{[^}]*\};",
        re.DOTALL,
    )
    step2, count = opp_pat.subn(NEW_OPP_ENTRIES, step1, count=1)
    return step2 if count == 1 else None


def patch_dtb_blob(dtb_blob: bytes, dtc: str):
    dtbs = split_dtbs(dtb_blob)
    if not dtbs:
        sys.exit("Error: no FDT (0xd00dfeed) blobs found in DTB payload")
    print(f"Found {len(dtbs)} DTB(s) in payload")

    patched_count = 0
    new_dtbs = []
    with tempfile.TemporaryDirectory() as tmp:
        for idx, dtb in enumerate(dtbs):
            in_dtb = os.path.join(tmp, f"dtb_{idx}.dtb")
            dts_path = os.path.join(tmp, f"dtb_{idx}.dts")
            out_dtb = os.path.join(tmp, f"dtb_{idx}_patched.dtb")
            open(in_dtb, "wb").write(dtb)

            subprocess.run([dtc, "-I", "dtb", "-O", "dts", "-o", dts_path, in_dtb], check=True, stderr=subprocess.DEVNULL)
            dts_text = open(dts_path, "r", encoding="utf-8", errors="ignore").read()

            patched_dts = patch_dts_text(dts_text)
            if patched_dts == "ALREADY_PATCHED":
                print(f"  [SKIP] DTB[{idx}] already contains 692 MHz OC table")
                new_dtbs.append(dtb)
            elif patched_dts is not None:
                open(dts_path, "w", encoding="utf-8").write(patched_dts)
                subprocess.run([dtc, "-I", "dts", "-O", "dtb", "-o", out_dtb, dts_path], check=True, stderr=subprocess.DEVNULL)
                new_dtbs.append(open(out_dtb, "rb").read())
                patched_count += 1
                print(f"  [OK] Patched DTB[{idx}] -> 692 MHz OC + -1 RPMh corner UV + 150 MHz idle")
            else:
                new_dtbs.append(dtb)

    if patched_count == 0:
        sys.exit("Error: no matching SM8150-AC speed-bin 1 (675 MHz) GPU table found!")
    return b"".join(new_dtbs), patched_count


def main():
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} <stock_boot_or_vendor_boot_or_dtb> <out_patched_file>")
        sys.exit(1)

    in_path, out_path = sys.argv[1], sys.argv[2]
    dtc = shutil.which("dtc")
    if not dtc:
        sys.exit("Error: 'dtc' not found in PATH (install via `brew install dtc` or `apt install device-tree-compiler`)")

    raw = bytearray(open(in_path, "rb").read())
    magic = bytes(raw[:8])

    # Case 1: vendor_boot.img (v3 or v4)
    if magic == b"VNDRBOOT":
        ver, page_size, _, _, ramdisk_size = struct.unpack_from("<IIIII", raw, 8)
        if ver not in (3, 4):
            sys.exit(f"Error: unsupported vendor_boot header v{ver}")
        hdr_size = 2112 if ver == 3 else 2128
        dtb_size_off = 2100
        dtb_size = struct.unpack_from("<I", raw, dtb_size_off)[0]
        dtb_off = align(hdr_size, page_size) + align(ramdisk_size, page_size)
        print(f"Detected vendor_boot v{ver} (page={page_size}, dtb_off=0x{dtb_off:x}, dtb_size={dtb_size})")

        combined, count = patch_dtb_blob(bytes(raw[dtb_off : dtb_off + dtb_size]), dtc)
        old_span = align(dtb_size, page_size)
        new_span = align(len(combined), page_size)

        if ver == 4 and new_span != old_span:
            sys.exit(f"Error: vendor_boot v4 DTB page span changed ({old_span} -> {new_span}); repack with mkbootimg")
        if dtb_off + new_span > len(raw):
            sys.exit("Error: patched DTB exceeds vendor_boot image size")

        struct.pack_into("<I", raw, dtb_size_off, len(combined))
        clear_span = max(old_span, new_span)
        raw[dtb_off : dtb_off + clear_span] = b"\x00" * clear_span
        raw[dtb_off : dtb_off + len(combined)] = combined
        open(out_path, "wb").write(raw)
        print(f"Saved patched vendor_boot: {out_path} (patched {count} DTB(s), delta={len(combined)-dtb_size:+d} bytes)")
        return

    # Case 2: boot.img v2 (MIUI 13/14, LineageOS, PixelOS, crDroid, AOSP with embedded DTB)
    if magic == b"ANDROID!":
        kernel_sz = struct.unpack_from("<I", raw, 8)[0]
        ramdisk_sz = struct.unpack_from("<I", raw, 16)[0]
        second_sz = struct.unpack_from("<I", raw, 24)[0]
        page_size = struct.unpack_from("<I", raw, 36)[0]
        hdr_ver = struct.unpack_from("<I", raw, 40)[0]
        if hdr_ver != 2:
            sys.exit(
                f"Error: boot.img header is v{hdr_ver} (DTB is NOT inside boot.img v3/v4 — patch vendor_boot.img instead!)"
            )
        dtbo_sz = struct.unpack_from("<I", raw, 1632)[0]
        hdr_sz = struct.unpack_from("<I", raw, 1644)[0] or 1660
        dtb_size_off = 1648
        dtb_size = struct.unpack_from("<I", raw, dtb_size_off)[0]
        dtb_off = (
            align(hdr_sz, page_size)
            + align(kernel_sz, page_size)
            + align(ramdisk_sz, page_size)
            + align(second_sz, page_size)
            + align(dtbo_sz, page_size)
        )
        print(f"Detected boot.img v2 (page={page_size}, dtb_off=0x{dtb_off:x}, dtb_size={dtb_size})")

        combined, count = patch_dtb_blob(bytes(raw[dtb_off : dtb_off + dtb_size]), dtc)
        old_span = align(dtb_size, page_size)
        new_span = align(len(combined), page_size)
        if dtb_off + new_span > len(raw):
            raw.extend(b"\x00" * (dtb_off + new_span - len(raw)))
        struct.pack_into("<I", raw, dtb_size_off, len(combined))
        clear_span = max(old_span, new_span)
        raw[dtb_off : dtb_off + clear_span] = b"\x00" * clear_span
        raw[dtb_off : dtb_off + len(combined)] = combined
        open(out_path, "wb").write(raw)
        print(f"Saved patched boot.img v2: {out_path} (patched {count} DTB(s), delta={len(combined)-dtb_size:+d} bytes)")
        return

    # Case 3: Raw DTB / concatenated dtb.img (AnyKernel3 / dtb partition)
    if bytes(raw[:4]) == FDT_MAGIC:
        print(f"Detected raw DTB blob ({len(raw)} bytes)")
        combined, count = patch_dtb_blob(bytes(raw), dtc)
        open(out_path, "wb").write(combined)
        print(f"Saved patched DTB: {out_path} (patched {count} DTB(s), delta={len(combined)-len(raw):+d} bytes)")
        return

    sys.exit(f"Error: unrecognized file format (magic={magic!r}). Expected vendor_boot.img, boot.img v2, or raw .dtb")


if __name__ == "__main__":
    main()
