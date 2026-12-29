#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
產生 JAVA共學趣自動化中心 原生 macOS AppIcon.icns：
- 優先使用 java-course-portal/assets/icon-512.png 作為高解析基底圖
- 若找不到（例如獨立 CI 環境），自動以純標準庫生成精密工程藍圓角圖示 PNG
- 透過 macOS 內建 sips + iconutil 產出完整 10 階解析度 AppIcon.icns
"""

import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib


def write_fallback_png(path: str, size: int = 512) -> None:
    """純標準庫生成 512x512 精密工程藍（#0369a1 -> #0c4a6e）圓角方塊 + 簡約齒輪核心 PNG。"""
    w = h = size
    cx = cy = size / 2.0
    radius = size * 0.22
    margin = size * 0.06
    inner_half = (size / 2.0) - margin - radius

    raw = bytearray()
    for y in range(h):
        raw.append(0)  # filter byte
        dy_c = y - cy
        for x in range(w):
            dx_c = x - cx
            # Signed distance to rounded square
            qx = abs(dx_c) - inner_half
            qy = abs(dy_c) - inner_half
            outside = math.hypot(max(qx, 0.0), max(qy, 0.0))
            inside = min(max(qx, qy), 0.0)
            dist = outside + inside - radius

            if dist > 1.0:
                raw.extend((0, 0, 0, 0))
                continue

            alpha = 255 if dist < -1.0 else int(max(0.0, min(1.0, (1.0 - dist) / 2.0)) * 255)
            # Engineering blue vertical + diagonal gradient
            t = max(0.0, min(1.0, (y * 0.75 + x * 0.25) / size))
            r = int(14 * (1 - t) + 12 * t)
            g = int(140 * (1 - t) + 52 * t)
            b = int(206 * (1 - t) + 104 * t)

            # Subtle top frosted glass sheen
            if dist < -2.0 and y < size * 0.45:
                sheen = max(0.0, 1.0 - (y / (size * 0.45))) * 0.18
                r = min(255, int(r + (255 - r) * sheen))
                g = min(255, int(g + (255 - g) * sheen))
                b = min(255, int(b + (255 - b) * sheen))

            # Crisp white geometric gear / ring emblem in center
            rad = math.hypot(dx_c, dy_c)
            ang = math.atan2(dy_c, dx_c)
            gear_r = size * 0.235 + math.cos(ang * 8.0) * (size * 0.028)
            in_gear = (size * 0.135 <= rad <= gear_r)
            in_dot = (rad <= size * 0.065)
            if in_gear or in_dot:
                r, g, b = 244, 249, 255

            raw.extend((r, g, b, alpha))

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def find_source_png(project_dir: str) -> str:
    candidates = [
        os.path.join(project_dir, "portal", "assets", "icon-512.png"),
        os.path.abspath(os.path.join(project_dir, "..", "java-course-portal", "assets", "icon-512.png")),
        os.path.abspath(os.path.join(project_dir, "..", "..", "01-web-and-apps", "java-course-portal", "assets", "icon-512.png")),
    ]
    for p in candidates:
        if os.path.isfile(p):
            return p
    return ""


def pack_icns_from_pngs(size_to_png: dict, out_icns: str) -> None:
    """依照 Apple ICNS 格式將標準 PNG 圖層封裝為原生 .icns（無須 XPC/iconutil）。"""
    # Apple ICNS OSType chunks that accept raw PNG payloads directly
    chunk_map = [
        (b"icp4", 16),
        (b"icp5", 32),
        (b"icp6", 64),
        (b"ic07", 128),
        (b"ic11", 32),   # 16x16@2x
        (b"ic12", 64),   # 32x32@2x
        (b"ic08", 256),
        (b"ic13", 256),  # 128x128@2x
        (b"ic09", 512),
        (b"ic14", 512),  # 256x256@2x
        (b"ic10", 1024), # 512x512@2x
    ]
    body = bytearray()
    for ostype, px in chunk_map:
        png_path = size_to_png.get(px)
        if not png_path or not os.path.isfile(png_path):
            continue
        with open(png_path, "rb") as f:
            payload = f.read()
        body.extend(ostype)
        body.extend(struct.pack(">I", 8 + len(payload)))
        body.extend(payload)

    os.makedirs(os.path.dirname(os.path.abspath(out_icns)), exist_ok=True)
    with open(out_icns, "wb") as f:
        f.write(b"icns")
        f.write(struct.pack(">I", 8 + len(body)))
        f.write(body)


def build_icns(project_dir: str, out_icns: str) -> None:
    tmp_dir = tempfile.mkdtemp(prefix="jca_icns_")
    try:
        src_png = find_source_png(project_dir)
        if not src_png:
            src_png = os.path.join(tmp_dir, "fallback-512.png")
            write_fallback_png(src_png, 512)

        iconset = os.path.join(tmp_dir, "AppIcon.iconset")
        os.makedirs(iconset, exist_ok=True)

        specs = [
            (16, "icon_16x16.png"),
            (32, "icon_16x16@2x.png"),
            (32, "icon_32x32.png"),
            (64, "icon_32x32@2x.png"),
            (128, "icon_128x128.png"),
            (256, "icon_128x128@2x.png"),
            (256, "icon_256x256.png"),
            (512, "icon_256x256@2x.png"),
            (512, "icon_512x512.png"),
            (1024, "icon_512x512@2x.png"),
        ]
        size_to_png = {}
        for px, fname in specs:
            dst = os.path.join(iconset, fname)
            subprocess.run(
                ["sips", "-s", "format", "png", "-z", str(px), str(px), src_png, "--out", dst],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            size_to_png.setdefault(px, dst)

        os.makedirs(os.path.dirname(os.path.abspath(out_icns)), exist_ok=True)
        res = subprocess.run(
            ["iconutil", "-c", "icns", iconset, "-o", out_icns],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if res.returncode != 0 or not os.path.isfile(out_icns):
            pack_icns_from_pngs(size_to_png, out_icns)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def main() -> None:
    if len(sys.argv) < 3:
        print("Usage: generate_icns.py <project_dir> <out_icns>", file=sys.stderr)
        sys.exit(2)
    build_icns(sys.argv[1], sys.argv[2])
    print(f"Generated {sys.argv[2]}")


if __name__ == "__main__":
    main()
