#!/usr/bin/env python3
"""
Patch Xiaomi Pad 5 (nabu / SM8150-AC v2) vendor_boot.img (v3) to enable:
  - Adreno 640 GPU Overclock to 692 MHz (NOM_L1 = 321 / 0x141, bus index 11)
  - -1 RPMh voltage corner undervolt across 675..345 MHz
  - 150 MHz deep idle frequency (MIN_SVS = 49 / 0x31)

Works across any dtc version (1.4 .. 1.8+) and any nabu vendor_boot v3 ROM image.

Requirements:
  - dtc (Device Tree Compiler, e.g. `brew install dtc` or `apt install device-tree-compiler`)

Usage:
  python3 patch_vendor_boot_oc692.py <stock_vendor_boot.img> <out_vendor_boot_oc692.img>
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
    """Find a balanced {...}; DTS node block starting at node_header_pattern and replace it."""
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
                old_block = text[start:end]
                new_block = replacement_fn(old_block)
                return text[:start] + new_block + text[end:]
        i += 1
    return None


def patch_dts_text(dts_text: str):
    if "opp-675000000 {" not in dts_text:
        return None
    if not re.search(r"qcom,gpu-pwrlevels-1\s*\{", dts_text):
        return None

    # 1. Replace qcom,gpu-pwrlevels-1 node with 692 MHz OC + 150 MHz idle table
    step1 = replace_node_block(
        dts_text,
        r"[ \t]*qcom,gpu-pwrlevels-1\s*\{",
        lambda _old: NEW_PWRLEVELS_1,
    )
    if not step1:
        return None

    # 2. Replace opp-675000000 .. opp-257000000 inside the GPU OPP table (preserving phandle)
    opp_pat = re.compile(
        r"[ \t]*opp-675000000\s*\{.*?opp-257000000\s*\{[^}]*\};",
        re.DOTALL,
    )
    step2, count = opp_pat.subn(NEW_OPP_ENTRIES, step1, count=1)
    if count != 1:
        return None
    return step2


def main():
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} <stock_vendor_boot.img> <out_vendor_boot_oc692.img>")
        sys.exit(1)

    in_img, out_img = sys.argv[1], sys.argv[2]
    dtc = shutil.which("dtc")
    if not dtc:
        sys.exit("Error: 'dtc' not found in PATH (install via brew install dtc / apt install device-tree-compiler)")

    raw = bytearray(open(in_img, "rb").read())
    if raw[:8] != b"VNDRBOOT":
        sys.exit("Error: input image does not have VNDRBOOT magic")

    ver, page_size, _, _, ramdisk_size = struct.unpack_from("<IIIII", raw, 8)
    if ver != 3:
        sys.exit(f"Error: expected vendor_boot header v3, got v{ver}")

    dtb_size = struct.unpack_from("<I", raw, 2100)[0]
    dtb_off = align(2112, page_size) + align(ramdisk_size, page_size)
    dtb_blob = bytes(raw[dtb_off : dtb_off + dtb_size])

    dtbs = split_dtbs(dtb_blob)
    print(f"Found {len(dtbs)} DTB(s) in vendor_boot (dtb_off=0x{dtb_off:x}, dtb_size={dtb_size})")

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
            if patched_dts is not None:
                open(dts_path, "w", encoding="utf-8").write(patched_dts)
                subprocess.run([dtc, "-I", "dts", "-O", "dtb", "-o", out_dtb, dts_path], check=True, stderr=subprocess.DEVNULL)
                new_dtbs.append(open(out_dtb, "rb").read())
                patched_count += 1
                print(f"  [OK] Patched DTB[{idx}] -> 692 MHz OC + -1 RPMh corner UV + 150 MHz idle")
            else:
                new_dtbs.append(dtb)

    if patched_count == 0:
        sys.exit("Error: no matching SM8150 v2 speed-bin 1 GPU table found!")

    combined = b"".join(new_dtbs)
    max_dtb_space = len(raw) - dtb_off
    if len(combined) > max_dtb_space:
        sys.exit(f"Error: patched DTB ({len(combined)} bytes) exceeds image space ({max_dtb_space} bytes)")

    struct.pack_into("<I", raw, 2100, len(combined))
    old_span = align(dtb_size, page_size)
    new_span = align(len(combined), page_size)
    clear_span = max(old_span, new_span)
    raw[dtb_off : dtb_off + clear_span] = b"\x00" * clear_span
    raw[dtb_off : dtb_off + len(combined)] = combined

    open(out_img, "wb").write(raw)
    print(f"Saved patched vendor_boot image: {out_img} (patched {patched_count} DTB(s), new dtb_size={len(combined)}, delta={len(combined)-dtb_size:+d} bytes)")


if __name__ == "__main__":
    main()
