#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scripts/hwt_inspect.py 的标准库 unittest 测试。

使用临时目录构造最小合成夹具，不依赖任何真实表盘文件。
运行：python3 -m unittest discover -s tests -p 'test_hwt_inspect.py' -v
"""

import contextlib
import importlib.util
import io
import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "hwt_inspect.py"

_spec = importlib.util.spec_from_file_location("hwt_inspect", SCRIPT)
hwt_inspect = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hwt_inspect)

DEFAULT_DESC = """<?xml version="1.0" encoding="utf-8"?>
<HwTheme>
  <title>Synthetic Face</title>
  <title-cn>合成表盘</title-cn>
  <author>Tester</author>
  <designer>Designer</designer>
  <screen>HWHD02</screen>
  <version>2.0.0</version>
</HwTheme>
""".encode("utf-8")


def make_bgra_blob(width=2, height=2):
    """构造 BGRA 图片块：2 个字面量像素 + 1 个 RLE 游程。"""
    assert width * height == 4
    stream = (
        b"\x01\x02\x03\xff"
        b"\x04\x05\x06\xff"
        + b"\x89\x67\x45\x23"
        + b"\x10\x20\x30\xff"
        + struct.pack("<I", 2)
    )
    return struct.pack("<4H", 0x2345, 0x8888, width, height) + stream


def make_rgb565_blob(width=2, height=2):
    """构造 RGB565 图片块：2 个 32 位字（4 像素），使用 RLE 游程。"""
    assert width * height == 4
    stream = (
        b"\x89\x67\x45\x23"
        + b"\x34\x12\x78\x56"
        + struct.pack("<I", 2)
    )
    return struct.pack("<4H", 0x2345, 0xF565, width, height) + stream


def make_image_blob(fmt, width, height, stream):
    return struct.pack("<4H", 0x2345, fmt, width, height) + stream


def make_binary(
    blobs,
    proto=b"\x12\x05A.323",
    marker=b"\x55" * 8,
    version=2,
    reserved=0,
    sentinels=None,
):
    """构造合法 com.huawei.watchface；sentinels 为要插入的哨兵索引集合。"""
    sentinels = set(sentinels or ())
    body = bytearray(marker)
    fat_entries = []
    pos = len(marker)
    blob_iter = iter(blobs)
    total_slots = len(blobs) + len(sentinels)
    for idx in range(total_slots):
        if idx in sentinels:
            fat_entries.append((0, 0))
        else:
            blob = next(blob_iter)
            fat_entries.append((pos, len(blob)))
            body += blob
            pos += len(blob)
    fat = b"".join(struct.pack("<II", off, size) for off, size in fat_entries)
    header = struct.pack(
        "<HHIII", version, len(proto), len(fat), len(body), reserved
    )
    return header + proto + fat + bytes(body)


def make_hwt_bytes(
    binary=None,
    description=DEFAULT_DESC,
    previews=True,
    include_watchface=True,
):
    """构造内存中的 .hwt ZIP 字节。"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        if include_watchface and binary is not None:
            zf.writestr("com.huawei.watchface", binary)
        if description is not None:
            zf.writestr("description.xml", description)
        if previews:
            zf.writestr("preview/cover.jpg", b"\xff\xd8\xff\xd9")
            zf.writestr("preview/aod.jpg", b"\xff\xd8\xff\xd9")
            zf.writestr("preview/icon_small.jpg", b"\xff\xd8\xff\xd9")
    return buf.getvalue()


def mark_zip_entries_encrypted(data):
    """把 ZIP 本地头与中央目录头的通用标志位 bit0 置位，模拟加密条目。"""
    buf = bytearray(data)
    for sig, flag_offset in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
        pos = 0
        while True:
            idx = buf.find(sig, pos)
            if idx < 0:
                break
            buf[idx + flag_offset] |= 0x01
            pos = idx + 4
    return bytes(buf)


def run_cli(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
    )


class HwtInspectTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, name, data):
        path = self.tmp / name
        path.write_bytes(data)
        return path

    def test_valid_v2_hwhd02_zip(self):
        binary = make_binary([make_bgra_blob(), make_rgb565_blob()])
        path = self.write("valid.hwt", make_hwt_bytes(binary))
        before = path.read_bytes()

        report = hwt_inspect.inspect_path(path)

        self.assertTrue(report["ok"])
        self.assertEqual(report["container"], "hwt")
        self.assertEqual(report["version"], 2)
        self.assertEqual(report["xmllen"], len(b"\x12\x05A.323"))
        self.assertEqual(report["maplen"], 16)
        self.assertEqual(report["binlen"], len(binary) - 16 - len(b"\x12\x05A.323") - 16)
        self.assertEqual(report["reserved"], 0)
        self.assertEqual(report["marker"], "55" * 8)
        self.assertEqual(report["description"]["screen"], "HWHD02")
        self.assertEqual(report["description"]["title"], "Synthetic Face")
        self.assertEqual(report["description"]["author"], "Tester")
        self.assertEqual(report["description"]["version"], "2.0.0")
        self.assertTrue(report["has_watchface"])
        self.assertTrue(report["watchface_parsed"])
        self.assertEqual(len(report["entries"]), 5)
        self.assertEqual(len(report["preview_entries"]), 3)
        self.assertEqual(len(report["fat"]), 2)
        self.assertEqual(len(report["images"]), 2)
        self.assertEqual(len(report["files"]), 2)
        self.assertEqual(report["warnings"], [])
        self.assertEqual(report["errors"], [])

        bgra, rgb565 = report["images"]
        self.assertEqual(bgra["name"], "001")
        self.assertEqual(bgra["magic"], 0x2345)
        self.assertEqual(bgra["fmt"], 0x8888)
        self.assertEqual(bgra["format_name"], "BGRA")
        self.assertEqual((bgra["width"], bgra["height"]), (2, 2))
        self.assertTrue(bgra["verified"])
        self.assertFalse(bgra["unverified"])
        self.assertEqual(bgra["decoded_words"], 4)
        self.assertEqual(bgra["expected_words"], 4)

        self.assertEqual(rgb565["name"], "002")
        self.assertEqual(rgb565["fmt"], 0xF565)
        self.assertEqual(rgb565["format_name"], "RGB565")
        self.assertTrue(rgb565["verified"])
        self.assertEqual(rgb565["decoded_words"], 2)
        self.assertEqual(rgb565["expected_words"], 2)
        self.assertEqual(path.read_bytes(), before)

    def test_valid_hwt_cli_json(self):
        binary = make_binary([make_bgra_blob(), make_rgb565_blob()])
        path = self.write("valid.hwt", make_hwt_bytes(binary))
        proc = run_cli(str(path), "--json")

        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        for key in (
            "version",
            "xmllen",
            "maplen",
            "binlen",
            "reserved",
            "marker",
            "fat",
            "files",
            "images",
            "warnings",
            "errors",
            "ok",
        ):
            self.assertIn(key, payload)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["description"]["screen"], "HWHD02")
        self.assertEqual(len(payload["images"]), 2)
        self.assertEqual(len(payload["fat"]), 2)
        self.assertEqual(payload["marker"], "5555555555555555")

    def test_valid_hwt_cli_text(self):
        binary = make_binary([make_bgra_blob(), make_rgb565_blob()])
        path = self.write("valid.hwt", make_hwt_bytes(binary))
        proc = run_cli(str(path))

        self.assertEqual(proc.returncode, 0)
        self.assertIn("HWHD02", proc.stdout)
        self.assertIn("marker", proc.stdout.lower())
        self.assertIn("5555555555555555", proc.stdout)
        self.assertIn("verified", proc.stdout)
        self.assertIn("通过", proc.stdout)

    def test_bare_binary_input(self):
        binary = make_binary([make_bgra_blob(), make_rgb565_blob()])
        path = self.write("com.huawei.watchface", binary)

        report = hwt_inspect.inspect_path(path)
        self.assertTrue(report["ok"])
        self.assertEqual(report["container"], "raw")
        self.assertEqual(report["entries"], [])
        self.assertEqual(len(report["images"]), 2)

        proc = run_cli(str(path), "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["container"], "raw")
        self.assertTrue(payload["ok"])
        self.assertEqual(len(payload["images"]), 2)

    def test_length_mismatch_is_error(self):
        binary = bytearray(make_binary([make_bgra_blob()]))
        # 把 binlen 改大 1 字节，破坏“16 + xmllen + maplen + binlen == len”
        old_binlen = struct.unpack_from("<I", binary, 8)[0]
        struct.pack_into("<I", binary, 8, old_binlen + 1)
        path = self.write("bad_length.hwt", make_hwt_bytes(bytes(binary)))

        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(any("长度不自洽" in err for err in report["errors"]))
        self.assertIsNone(report["marker"])
        self.assertEqual(report["images"], [])

        proc = run_cli(str(path), "--json")
        self.assertEqual(proc.returncode, 1)
        payload = json.loads(proc.stdout)
        self.assertFalse(payload["ok"])
        self.assertTrue(payload["errors"])

    def test_maplen_not_multiple_of_8(self):
        binary = make_binary([make_bgra_blob()])
        binary = bytearray(binary)
        old_maplen = struct.unpack_from("<I", binary, 4)[0]
        struct.pack_into("<I", binary, 4, old_maplen + 1)
        path = self.write("bad_maplen.hwt", make_hwt_bytes(bytes(binary)))

        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(any("maplen" in err for err in report["errors"]))

    def test_fat_out_of_range(self):
        blob = make_bgra_blob()
        proto = b"\x12\x05A.323"
        marker = b"\x55" * 8
        body = marker + blob
        # FAT offset+size 超出 binlen
        fat = struct.pack("<II", 8, len(blob) + 16)
        header = struct.pack("<HHIII", 2, len(proto), len(fat), len(body), 0)
        binary = header + proto + fat + body
        path = self.write("bad_fat.hwt", make_hwt_bytes(binary))

        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(any("越界" in err for err in report["errors"]))
        self.assertEqual(len(report["images"]), 1)
        self.assertFalse(report["images"][0]["verified"])
        self.assertIsNotNone(report["images"][0]["error"])

        proc = run_cli(str(path))
        self.assertEqual(proc.returncode, 1)
        self.assertIn("越界", proc.stdout)

    def test_fat_offset_inside_marker_rejected(self):
        blob = make_bgra_blob()
        proto = b""
        marker = b"\x55" * 8
        body = marker + blob
        fat = struct.pack("<II", 0, len(blob))
        header = struct.pack("<HHIII", 2, len(proto), len(fat), len(body), 0)
        path = self.write("bad_off.hwt", make_hwt_bytes(header + proto + fat + body))

        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(any("标记区" in err for err in report["errors"]))

    def test_truncated_binary_is_error(self):
        binary = make_binary([make_bgra_blob()])
        path = self.write("truncated.hwt", make_hwt_bytes(binary[:-5]))

        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(any("长度不自洽" in err for err in report["errors"]))

        proc = run_cli(str(path), "--json")
        self.assertEqual(proc.returncode, 1)
        self.assertFalse(json.loads(proc.stdout)["ok"])

    def test_short_binary_is_error(self):
        path = self.write("short.watchface", b"\x02\x00\x00\x00")
        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(any("不足 16 字节" in err for err in report["errors"]))
        self.assertEqual(run_cli(str(path)).returncode, 1)

    def test_invalid_zip_is_error(self):
        path = self.write("not_zip.hwt", b"this is not a zip file")
        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(any("ZIP" in err for err in report["errors"]))

        proc = run_cli(str(path), "--json")
        self.assertEqual(proc.returncode, 1)
        payload = json.loads(proc.stdout)
        self.assertFalse(payload["ok"])
        self.assertTrue(payload["errors"])

    def test_empty_file_is_error(self):
        path = self.write("empty.hwt", b"")
        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(any("为空" in err for err in report["errors"]))

        proc = run_cli(str(path), "--json")
        self.assertEqual(proc.returncode, 1)
        self.assertFalse(json.loads(proc.stdout)["ok"])

    def test_missing_file_is_error(self):
        missing = self.tmp / "does_not_exist.hwt"
        report = hwt_inspect.inspect_path(missing)
        self.assertFalse(report["ok"])
        self.assertTrue(any("无法读取" in err for err in report["errors"]))
        proc = run_cli(str(missing), "--json")
        self.assertEqual(proc.returncode, 1)
        self.assertFalse(json.loads(proc.stdout)["ok"])

    def test_unknown_format_marks_unverified_without_crash(self):
        blob = make_image_blob(0x1234, 2, 2, b"\x00\x01\x02\x03")
        binary = make_binary([blob])
        path = self.write("unknown_fmt.hwt", make_hwt_bytes(binary))

        report = hwt_inspect.inspect_path(path)
        self.assertTrue(report["ok"])
        self.assertEqual(len(report["images"]), 1)
        img = report["images"][0]
        self.assertEqual(img["fmt"], 0x1234)
        self.assertTrue(img["unverified"])
        self.assertFalse(img["verified"])
        self.assertIsNone(img["format_name"])
        self.assertTrue(any("unverified" in w for w in report["warnings"]))
        self.assertEqual(run_cli(str(path)).returncode, 0)

    def test_sentinel_fat_entry_skipped(self):
        binary = make_binary([make_bgra_blob(), make_rgb565_blob()], sentinels={1})
        path = self.write("sentinel.hwt", make_hwt_bytes(binary))

        report = hwt_inspect.inspect_path(path)
        self.assertTrue(report["ok"])
        self.assertEqual(len(report["fat"]), 3)
        self.assertTrue(report["fat"][1]["sentinel"])
        self.assertEqual(report["fat"][1]["size"], 0)
        self.assertEqual(len(report["images"]), 2)
        proc = run_cli(str(path))
        self.assertEqual(proc.returncode, 0)
        self.assertIn("哨兵项", proc.stdout)

    def test_missing_zip_entries_only_warn(self):
        path = self.write(
            "no_watchface.hwt",
            make_hwt_bytes(binary=None, description=DEFAULT_DESC, previews=False),
        )
        report = hwt_inspect.inspect_path(path)
        self.assertTrue(report["ok"])
        self.assertIsNone(report["version"])
        self.assertFalse(report["has_watchface"])
        warnings_text = "\n".join(report["warnings"])
        self.assertIn("com.huawei.watchface", warnings_text)
        self.assertIn("preview/", warnings_text)
        self.assertEqual(run_cli(str(path)).returncode, 0)

    def test_missing_description_and_preview_warn(self):
        binary = make_binary([make_bgra_blob()])
        path = self.write(
            "bare_payload.hwt",
            make_hwt_bytes(binary, description=None, previews=False),
        )
        report = hwt_inspect.inspect_path(path)
        self.assertTrue(report["ok"])
        self.assertEqual(report["description"], {})
        warnings_text = "\n".join(report["warnings"])
        self.assertIn("description.xml", warnings_text)
        self.assertIn("preview/", warnings_text)
        self.assertEqual(len(report["images"]), 1)

    def test_screen_mismatch_warns_but_ok(self):
        desc = DEFAULT_DESC.replace(b"HWHD02", b"HWHD01")
        binary = make_binary([make_bgra_blob()])
        path = self.write("screen01.hwt", make_hwt_bytes(binary, description=desc))

        report = hwt_inspect.inspect_path(path)
        self.assertTrue(report["ok"])
        self.assertEqual(report["description"]["screen"], "HWHD01")
        self.assertTrue(any("HWHD01" in w for w in report["warnings"]))

    def test_rle_count_overflow_is_error(self):
        stream = b"\x89\x67\x45\x23" + b"\x10\x20\x30\xff" + struct.pack("<I", 100)
        blob = make_image_blob(0x8888, 2, 2, stream)
        binary = make_binary([blob])
        path = self.write("rle_overflow.hwt", make_hwt_bytes(binary))

        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(any("RLE" in err for err in report["errors"]))
        self.assertFalse(report["images"][0]["verified"])
        self.assertEqual(run_cli(str(path)).returncode, 1)

    def test_rle_truncated_is_error(self):
        stream = b"\x89\x67\x45\x23\x10\x20\x30\xff"  # 缺少 count
        blob = make_image_blob(0x8888, 2, 2, stream)
        binary = make_binary([blob])
        path = self.write("rle_truncated.hwt", make_hwt_bytes(binary))

        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(any("截断" in err for err in report["errors"]))

    def test_short_pixel_stream_is_error(self):
        # 只有 1 个字面量，宽高需要 4 个字
        blob = make_image_blob(0x8888, 2, 2, b"\x01\x02\x03\x04")
        binary = make_binary([blob])
        path = self.write("short_pixels.hwt", make_hwt_bytes(binary))

        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(any("终止位置" in err for err in report["errors"]))

    def test_bad_magic_is_error(self):
        blob = struct.pack("<4H", 0x1111, 0x8888, 2, 2) + b"\x00" * 16
        binary = make_binary([blob])
        path = self.write("bad_magic.hwt", make_hwt_bytes(binary))

        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(any("魔数" in err for err in report["errors"]))

    def test_marker_is_reported_from_offset_not_searched(self):
        marker = b"\x2e\x2e\x2e\x2e\x01\x00\x00\x01"
        binary = make_binary([make_bgra_blob()], marker=marker)
        path = self.write("marker_2e.hwt", make_hwt_bytes(binary))

        report = hwt_inspect.inspect_path(path)
        self.assertTrue(report["ok"])
        self.assertEqual(report["marker"], "2e2e2e2e01000001")
        self.assertEqual(
            report["marker_offset"],
            16 + report["xmllen"] + report["maplen"],
        )
        self.assertEqual(report["marker_offset"], len(binary) - report["binlen"])

    def test_malformed_utf8_zip_name_is_error(self):
        raw = bytearray(
            make_hwt_bytes(make_binary([make_bgra_blob()]))
        )
        old_name = b"description.xml"
        bad_name = b"\xffescription.xml"
        self.assertEqual(len(old_name), len(bad_name))
        self.assertIn(old_name, raw)
        raw = bytearray(bytes(raw).replace(old_name, bad_name))
        # 给本地文件头与中央目录文件头都置位 UTF-8 标志（bit 0x800）
        pos = 0
        while True:
            idx = raw.find(b"PK\x03\x04", pos)
            if idx < 0:
                break
            flags = struct.unpack_from("<H", raw, idx + 6)[0] | 0x800
            struct.pack_into("<H", raw, idx + 6, flags)
            pos = idx + 4
        pos = 0
        while True:
            idx = raw.find(b"PK\x01\x02", pos)
            if idx < 0:
                break
            flags = struct.unpack_from("<H", raw, idx + 8)[0] | 0x800
            struct.pack_into("<H", raw, idx + 8, flags)
            pos = idx + 4
        path = self.write("bad_utf8_name.hwt", bytes(raw))

        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(report["errors"])
        self.assertTrue(any("ZIP" in err for err in report["errors"]))

        proc = run_cli(str(path), "--json")
        self.assertEqual(proc.returncode, 1)
        self.assertNotIn("Traceback", proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertFalse(payload["ok"])
        self.assertTrue(payload["errors"])

    def test_input_file_over_limit_rejected_by_stat(self):
        binary = make_binary([make_bgra_blob()])
        path = self.write("over_input.hwt", make_hwt_bytes(binary))
        with mock.patch.object(hwt_inspect, "MAX_INPUT_BYTES", 100):
            report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(any("输入文件过大" in err for err in report["errors"]))
        self.assertEqual(report["input"]["size"], path.stat().st_size)
        self.assertEqual(report["entries"], [])
        self.assertIsNone(report["version"])

    def test_description_entry_over_limit_rejected(self):
        big_desc = DEFAULT_DESC + b"<!--" + b"A" * 200 + b"-->"
        binary = make_binary([make_bgra_blob()])
        path = self.write(
            "over_desc.hwt", make_hwt_bytes(binary, description=big_desc)
        )
        with mock.patch.object(hwt_inspect, "MAX_DESCRIPTION_BYTES", 64):
            report = hwt_inspect.inspect_path(path)
            self.assertFalse(report["ok"])
            self.assertTrue(
                any("description.xml" in e and "上限" in e for e in report["errors"])
            )
            # description 被跳过，但 watchface 仍继续检查
            self.assertEqual(len(report["images"]), 1)
            self.assertTrue(report["watchface_parsed"])

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = hwt_inspect.main([str(path), "--json"])
            self.assertEqual(rc, 1)
            payload = json.loads(buf.getvalue())
            self.assertFalse(payload["ok"])
            self.assertTrue(payload["errors"])

    def test_watchface_entry_over_limit_rejected(self):
        binary = make_binary([make_bgra_blob()])
        path = self.write("over_watchface.hwt", make_hwt_bytes(binary))
        with mock.patch.object(hwt_inspect, "MAX_WATCHFACE_BYTES", 16):
            report = hwt_inspect.inspect_path(path)
            self.assertFalse(report["ok"])
            self.assertTrue(
                any(
                    "com.huawei.watchface" in e and "上限" in e
                    for e in report["errors"]
                )
            )
            self.assertTrue(report["has_watchface"])
            self.assertFalse(report["watchface_parsed"])
            self.assertEqual(report["images"], [])
            self.assertIsNone(report["version"])

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = hwt_inspect.main([str(path), "--json"])
            self.assertEqual(rc, 1)
            payload = json.loads(buf.getvalue())
            self.assertFalse(payload["ok"])
            self.assertTrue(payload["errors"])

    def test_zip_bomb_high_compression_ratio_rejected(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            # 10 MB 零字节，高压缩比，压缩后仅约 10 KB
            zf.writestr("com.huawei.watchface", b"\x00" * (10 * 1024 * 1024))
            zf.writestr("description.xml", DEFAULT_DESC)
            zf.writestr("preview/cover.jpg", b"\xff\xd8\xff\xd9")
        data = buf.getvalue()
        self.assertLess(len(data), 200 * 1024)
        path = self.write("bomb.hwt", data)
        with mock.patch.object(hwt_inspect, "MAX_WATCHFACE_BYTES", 64 * 1024):
            report = hwt_inspect.inspect_path(path)
            self.assertFalse(report["ok"])
            self.assertTrue(
                any(
                    "com.huawei.watchface" in e and "上限" in e
                    for e in report["errors"]
                )
            )
            self.assertEqual(report["images"], [])
            self.assertTrue(report["has_watchface"])
            self.assertFalse(report["watchface_parsed"])

            buf_out = io.StringIO()
            with contextlib.redirect_stdout(buf_out):
                rc = hwt_inspect.main([str(path), "--json"])
            self.assertEqual(rc, 1)
            payload = json.loads(buf_out.getvalue())
            self.assertFalse(payload["ok"])
            self.assertTrue(payload["errors"])

    def test_valid_small_pack_under_custom_limits(self):
        binary = make_binary([make_bgra_blob(), make_rgb565_blob()])
        path = self.write("small_limits.hwt", make_hwt_bytes(binary))
        with (
            mock.patch.object(hwt_inspect, "MAX_INPUT_BYTES", 4096),
            mock.patch.object(hwt_inspect, "MAX_DESCRIPTION_BYTES", 1024),
            mock.patch.object(hwt_inspect, "MAX_WATCHFACE_BYTES", 1024),
        ):
            report = hwt_inspect.inspect_path(path)
        self.assertTrue(report["ok"])
        self.assertEqual(report["errors"], [])
        self.assertEqual(len(report["images"]), 2)

    def test_rle_count_zero_is_error(self):
        stream = b"\x89\x67\x45\x23" + b"\x10\x20\x30\xff" + struct.pack("<I", 0)
        blob = make_image_blob(0x8888, 2, 2, stream)
        binary = make_binary([blob])
        path = self.write("rle_zero.hwt", make_hwt_bytes(binary))

        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(any("重复次数为 0" in err for err in report["errors"]))
        self.assertFalse(report["images"][0]["verified"])

    def test_pixel_stream_not_multiple_of_four(self):
        blob = make_image_blob(0x8888, 2, 2, b"\x01\x02\x03\x04\x05\x06")
        binary = make_binary([blob])
        path = self.write("stream_align.hwt", make_hwt_bytes(binary))

        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(any("不是 4 的倍数" in err for err in report["errors"]))

    def test_zero_dimensions_is_error(self):
        blob = make_image_blob(0x8888, 0, 2, b"")
        binary = make_binary([blob])
        path = self.write("zero_dim.hwt", make_hwt_bytes(binary))

        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(any("宽高非法" in err for err in report["errors"]))

    def test_binlen_less_than_8_is_error(self):
        proto = b""
        fat = struct.pack("<II", 8, 8)
        body = b"\x55" * 4
        header = struct.pack("<HHIII", 2, len(proto), len(fat), len(body), 0)
        path = self.write(
            "short_binlen.hwt", make_hwt_bytes(header + proto + fat + body)
        )

        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(any("binlen" in err and "8" in err for err in report["errors"]))
        self.assertIsNone(report["marker"])

    def test_fat_size_less_than_8_is_error(self):
        proto = b""
        marker = b"\x55" * 8
        body = marker + b"\x00" * 4
        fat = struct.pack("<II", 8, 4)
        header = struct.pack("<HHIII", 2, len(proto), len(fat), len(body), 0)
        path = self.write(
            "small_size.hwt", make_hwt_bytes(header + proto + fat + body)
        )

        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(
            any("size=4" in err and "小于图片最小头部" in err for err in report["errors"])
        )

    def test_fat_overlap_is_error(self):
        blob1 = make_bgra_blob()
        blob2 = make_rgb565_blob()
        proto = b""
        marker = b"\x55" * 8
        body = marker + blob1 + blob2
        # 第二项从 offset=16 开始，与第一项 [8, 8+len(blob1)) 重叠
        fat = struct.pack("<II", 8, len(blob1)) + struct.pack("<II", 16, len(blob2))
        header = struct.pack("<HHIII", 2, len(proto), len(fat), len(body), 0)
        path = self.write(
            "overlap.hwt", make_hwt_bytes(header + proto + fat + body)
        )

        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(any("重叠" in err for err in report["errors"]))
        self.assertTrue(all(not img["verified"] for img in report["images"]))
        self.assertTrue(all(img["error"] for img in report["images"]))
        self.assertEqual(run_cli(str(path)).returncode, 1)

    def test_malformed_description_xml_warns_only(self):
        binary = make_binary([make_bgra_blob()])
        path = self.write(
            "broken_desc.hwt",
            make_hwt_bytes(binary, description=b"<HwTheme><title>broken"),
        )

        report = hwt_inspect.inspect_path(path)
        self.assertTrue(report["ok"])
        self.assertEqual(report["errors"], [])
        self.assertTrue(
            any("description.xml 解析失败" in warning for warning in report["warnings"])
        )
        self.assertEqual(len(report["images"]), 1)
        self.assertEqual(run_cli(str(path)).returncode, 0)

    def test_encrypted_zip_entry_is_error(self):
        binary = make_binary([make_bgra_blob(), make_rgb565_blob()])
        data = mark_zip_entries_encrypted(make_hwt_bytes(binary))
        path = self.write("encrypted.hwt", data)

        report = hwt_inspect.inspect_path(path)
        self.assertFalse(report["ok"])
        self.assertTrue(report["errors"])

        proc = run_cli(str(path), "--json")
        self.assertEqual(proc.returncode, 1)
        payload = json.loads(proc.stdout)
        self.assertFalse(payload["ok"])
        self.assertTrue(payload["errors"])

    def test_help_output(self):
        proc = run_cli("--help")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("只读", proc.stdout)
        self.assertIn("--json", proc.stdout)
        self.assertIn("局限", proc.stdout)
        self.assertIn("大小上限", proc.stdout)
        self.assertIn(str(hwt_inspect.MAX_INPUT_BYTES), proc.stdout)
        self.assertIn(str(hwt_inspect.MAX_DESCRIPTION_BYTES), proc.stdout)
        self.assertIn(str(hwt_inspect.MAX_WATCHFACE_BYTES), proc.stdout)


if __name__ == "__main__":
    unittest.main()
