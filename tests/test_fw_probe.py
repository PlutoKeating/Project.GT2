import hashlib
import importlib.util
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "fw_probe.py"

_spec = importlib.util.spec_from_file_location("fw_probe", SCRIPT)
fw_probe = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fw_probe)


def build_firmware_bytes(
    components=None,
    *,
    codename="Latona",
    version="9.9.9.9",
    build_date="2024.01.02",
    build_time="03:04:05",
    gap=b"\x00\xff",
    trailing=b"\x00" * 256,
    digest_override=None,
):
    """构造最小合法合成夹具（不依赖 180MB 样本）。"""
    if components is None:
        components = [
            (1, "TEST1", b"hello component one"),
            (2, "2.0.0.1", b"second component payload"),
        ]

    entries = bytearray()
    payload = bytearray()
    for index, (component_id, label, data) in enumerate(components):
        label_bytes = label.encode("ascii")
        if len(label_bytes) > 10:
            raise ValueError("label too long for 10-byte field")
        digest = digest_override
        if digest is None:
            digest = hashlib.sha256(data).digest()
        entries += struct.pack("<H", component_id)
        entries += label_bytes.ljust(10, b"\x00")
        entries += struct.pack("<I", len(data))
        entries += digest
        payload += data

    table_bytes = len(entries)
    payload_offset = 0xB4 + table_bytes + len(gap)
    header = bytearray(0xB0)
    struct.pack_into("<HHII", header, 0, 1, 0x88, payload_offset, 1)
    header[0x0C:0x0C + len(codename)] = codename.encode("ascii")
    header[0x4C:0x4C + len(version)] = version.encode("ascii")
    struct.pack_into("<HH", header, 0x8C, 2, 32)
    header[0x90:0x90 + len(build_date)] = build_date.encode("ascii")
    header[0xA0:0xA0 + len(build_time)] = build_time.encode("ascii")
    table_header = struct.pack("<HH", 5, table_bytes)
    return bytes(header) + table_header + bytes(entries) + gap + bytes(payload) + trailing


def build_filelist_xml(filename, md5hex, size, version="9.9.9.9"):
    return build_multi_filelist_xml(
        [
            {
                "spath": filename,
                "dpath": filename,
                "md5": md5hex,
                "size": size,
                "packageName": "com.huawei.LTN-B19.firmware",
                "versionName": version,
            }
        ]
    )


def build_multi_filelist_xml(entries, component_name="com.huawei.LTN-B19.firmware"):
    file_blocks = []
    for entry in entries:
        package = entry.get("packageName")
        package_xml = f"<packageName>{package}</packageName>" if package is not None else ""
        file_blocks.append(
            "<file>\n"
            f"<spath>{entry['spath']}</spath>\n"
            f"<dpath>{entry.get('dpath', entry['spath'])}</dpath>\n"
            "<operation>c</operation>\n"
            f"<md5>{entry['md5']}</md5>\n"
            f"<size>{entry['size']}</size>\n"
            f"{package_xml}\n"
            f"<versionName>{entry['versionName']}</versionName>\n"
            "<versionCode>0</versionCode>\n"
            "</file>"
        )
    component_xml = (
        f"<component>\n<name>{component_name}</name>\n<compress>0</compress>\n</component>\n"
        if component_name is not None
        else ""
    )
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<root>\n"
        f"{component_xml}"
        "<files>\n"
        + "\n".join(file_blocks)
        + "\n</files>\n</root>\n"
    )


def run_cli(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
    )


class FwProbeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.tmpdir = Path(self.tmp.name)

    def write_fixture(self, data, name="Latona_test.bin.apk"):
        path = self.tmpdir / name
        path.write_bytes(data)
        return path

    def test_parse_valid_fixture_fields(self):
        data = build_firmware_bytes()
        path = self.write_fixture(data)
        result = fw_probe.probe_file(str(path))

        self.assertTrue(result["ok"])
        self.assertTrue(result["read_only"])
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["input"]["size"], len(data))
        self.assertEqual(result["input"]["md5"], hashlib.md5(data).hexdigest())
        self.assertEqual(result["input"]["sha256"], hashlib.sha256(data).hexdigest())

        header = result["header"]
        self.assertEqual(header["codename"]["value"], "Latona")
        self.assertEqual(header["version"]["value"], "9.9.9.9")
        self.assertEqual(header["build_date"]["value"], "2024.01.02")
        self.assertEqual(header["build_time"]["value"], "03:04:05")
        self.assertEqual(header["fields"][2]["value"], 0xB4 + 96 + 2)

        table = result["component_table"]
        self.assertEqual(table["entry_count"], 2)
        self.assertEqual(table["header"]["table_bytes"]["value"], 96)
        entries = table["entries"]
        self.assertEqual(entries[0]["id"], 1)
        self.assertEqual(entries[0]["label"], "TEST1")
        self.assertEqual(entries[0]["size"], len(b"hello component one"))
        self.assertEqual(entries[0]["inferred_offset"], 0xB4 + 96 + 2)
        self.assertTrue(entries[0]["digest_matches_sha256"])
        self.assertEqual(entries[1]["id"], 2)
        self.assertEqual(entries[1]["label"], "2.0.0.1")
        self.assertTrue(entries[1]["digest_matches_sha256"])

        self.assertEqual(table["digest_status"], "unverified")
        gap = result["gap_between_table_and_payload"]
        self.assertEqual(gap["size"], 2)
        self.assertEqual(gap["preview_size"], 2)
        self.assertFalse(gap["truncated"])
        self.assertEqual(gap["raw_hex"], "00ff")
        payload = result["payload"]
        self.assertEqual(payload["offset"], 0xB4 + 96 + 2)
        self.assertEqual(payload["trailing_size"], 256)
        self.assertEqual(payload["tail"]["size"], 256)
        self.assertTrue(0.0 <= payload["entropy_full"] <= 8.0)

    def test_digest_mismatch_is_recorded_not_fatal(self):
        data = build_firmware_bytes(digest_override=b"\x00" * 32)
        path = self.write_fixture(data)
        result = fw_probe.probe_file(str(path))
        self.assertTrue(result["ok"])
        self.assertFalse(result["component_table"]["entries"][0]["digest_matches_sha256"])
        self.assertFalse(result["component_table"]["entries"][1]["digest_matches_sha256"])

    def test_constant_payload_entropy_zero(self):
        data = build_firmware_bytes(
            components=[(1, "CONST", b"A" * 1024)],
            trailing=b"",
        )
        path = self.write_fixture(data)
        result = fw_probe.probe_file(str(path))
        self.assertEqual(result["payload"]["entropy_full"], 0.0)
        self.assertEqual(result["payload"]["trailing_size"], 0)

    def test_filelist_match_cli_json(self):
        data = build_firmware_bytes()
        path = self.write_fixture(data)
        before = path.read_bytes()
        filelist = self.tmpdir / "filelist.xml"
        filelist.write_text(
            build_filelist_xml(path.name, hashlib.md5(data).hexdigest().upper(), len(data)),
            encoding="utf-8",
        )
        proc = run_cli(str(path), "--filelist", str(filelist), "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertTrue(result["ok"])
        self.assertIsNotNone(result["filelist"])
        self.assertTrue(result["filelist"]["md5_match"])
        self.assertTrue(result["filelist"]["size_match"])
        self.assertTrue(result["filelist"]["verified"])
        self.assertEqual(result["filelist"]["component_name"], "com.huawei.LTN-B19.firmware")
        self.assertEqual(path.read_bytes(), before)

    def test_filelist_md5_mismatch_fails(self):
        data = build_firmware_bytes()
        path = self.write_fixture(data)
        filelist = self.tmpdir / "filelist.xml"
        filelist.write_text(
            build_filelist_xml(path.name, "0" * 32, len(data)),
            encoding="utf-8",
        )
        proc = run_cli(str(path), "--filelist", str(filelist), "--json")
        self.assertNotEqual(proc.returncode, 0)
        result = json.loads(proc.stdout)
        self.assertFalse(result["ok"])
        self.assertFalse(result["filelist"]["md5_match"])
        self.assertTrue(result["filelist"]["size_match"])
        self.assertTrue(any("MD5" in err for err in result["errors"]))

        text_proc = run_cli(str(path), "--filelist", str(filelist))
        self.assertNotEqual(text_proc.returncode, 0)
        self.assertIn("MD5", text_proc.stderr + text_proc.stdout)

    def test_filelist_size_mismatch_fails(self):
        data = build_firmware_bytes()
        path = self.write_fixture(data)
        filelist = self.tmpdir / "filelist.xml"
        filelist.write_text(
            build_filelist_xml(path.name, hashlib.md5(data).hexdigest(), len(data) + 1),
            encoding="utf-8",
        )
        result = fw_probe.probe_file(str(path), str(filelist))
        self.assertFalse(result["ok"])
        self.assertTrue(result["filelist"]["md5_match"])
        self.assertFalse(result["filelist"]["size_match"])
        self.assertTrue(any("大小" in err for err in result["errors"]))

    def test_truncated_table_fails(self):
        data = build_firmware_bytes()
        table_bytes = struct.unpack_from("<H", data, 0xB2)[0]
        cut = 0xB4 + table_bytes - 7
        path = self.write_fixture(data[:cut])
        proc = run_cli(str(path), "--json")
        self.assertNotEqual(proc.returncode, 0)
        result = json.loads(proc.stdout)
        self.assertFalse(result["ok"])
        self.assertIn("组件表超出文件末尾", result["error"])

    def test_truncated_payload_fails(self):
        data = build_firmware_bytes(trailing=b"")
        path = self.write_fixture(data[:-3])
        proc = run_cli(str(path), "--json")
        self.assertNotEqual(proc.returncode, 0)
        result = json.loads(proc.stdout)
        self.assertFalse(result["ok"])
        self.assertIn("大小之和超出文件末尾", result["error"])

    def test_invalid_random_input_fails(self):
        path = self.write_fixture(b"PK\x03\x04" + b"\x11" * 300)
        proc = run_cli(str(path))
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("magic", proc.stderr)

        json_proc = run_cli(str(path), "--json")
        self.assertNotEqual(json_proc.returncode, 0)
        payload = json.loads(json_proc.stdout)
        self.assertEqual(payload["tool"], "fw_probe.py")
        self.assertTrue(payload["read_only"])
        self.assertFalse(payload["ok"])
        self.assertIn("magic", payload["error"])
        self.assertEqual(payload["errors"], [payload["error"]])
        self.assertTrue(payload["warning"])

    def test_gap_preview_truncated_for_large_gap(self):
        gap = bytes(range(200)) * 1  # 200 字节，超过 64 字节预览上限
        gap = gap[:200]
        data = build_firmware_bytes(
            components=[(1, "GAP", b"payload")],
            gap=gap,
            trailing=b"",
        )
        path = self.write_fixture(data)
        result = fw_probe.probe_file(str(path))
        self.assertTrue(result["ok"])
        table = result["component_table"]
        gap_info = result["gap_between_table_and_payload"]
        self.assertEqual(gap_info["size"], 200)
        self.assertEqual(gap_info["preview_size"], 64)
        self.assertTrue(gap_info["truncated"])
        self.assertEqual(gap_info["raw_hex"], gap[:64].hex())
        self.assertEqual(table["entries"][0]["inferred_offset"], 0xB4 + 48 + 200)

    def test_sparse_large_gap_does_not_allocate_whole_gap(self):
        sparse_size = 2 * 1024 * 1024
        data = bytearray(
            build_firmware_bytes(
                components=[(1, "ZERO", b"")],
                gap=b"",
                trailing=b"",
            )
        )
        table_end = 0xB4 + 48
        struct.pack_into("<I", data, 4, sparse_size)
        path = self.tmpdir / "sparse.bin.apk"
        with open(path, "wb") as handle:
            handle.write(data[:table_end])
            handle.truncate(sparse_size)
        result = fw_probe.probe_file(str(path))
        self.assertTrue(result["ok"])
        self.assertEqual(result["input"]["size"], sparse_size)
        self.assertEqual(result["payload"]["size"], 0)
        gap_info = result["gap_between_table_and_payload"]
        self.assertEqual(gap_info["size"], sparse_size - table_end)
        self.assertEqual(gap_info["preview_size"], 64)
        self.assertTrue(gap_info["truncated"])
        self.assertEqual(gap_info["raw_hex"], "00" * 64)

    def test_oversized_table_bytes_rejected(self):
        data = bytearray(build_firmware_bytes())
        struct.pack_into("<H", data, 0xB2, 0xFFF0)  # 65520 > MAX_TABLE_BYTES(49152)，且为 48 的倍数
        path = self.write_fixture(bytes(data))
        proc = run_cli(str(path), "--json")
        self.assertNotEqual(proc.returncode, 0)
        payload = json.loads(proc.stdout)
        self.assertFalse(payload["ok"])
        self.assertIn("组件表过大", payload["error"])
        self.assertEqual(payload["errors"], [payload["error"]])

    def test_malformed_table_bytes_rejected(self):
        data = bytearray(build_firmware_bytes())
        struct.pack_into("<H", data, 0xB2, 47)
        path = self.write_fixture(bytes(data))
        with self.assertRaises(fw_probe.ProbeError) as ctx:
            fw_probe.probe_file(str(path))
        self.assertIn("组件表字节数非法", str(ctx.exception))

    def test_filelist_uses_matched_entry_version_and_package(self):
        data = build_firmware_bytes()
        path = self.write_fixture(data)
        md5hex = hashlib.md5(data).hexdigest()
        xml = build_multi_filelist_xml(
            [
                {
                    "spath": "other.bin.apk",
                    "dpath": "other.bin.apk",
                    "md5": "1" * 32,
                    "size": 123,
                    "packageName": "com.huawei.WRONG.firmware",
                    "versionName": "0.0.0.1",
                },
                {
                    "spath": path.name,
                    "dpath": path.name,
                    "md5": md5hex,
                    "size": len(data),
                    "packageName": "com.huawei.LTN-B19.firmware",
                    "versionName": "7.7.7.7",
                },
            ],
            component_name="com.huawei.ROOT.firmware",
        )
        filelist = self.tmpdir / "filelist.xml"
        filelist.write_text(xml, encoding="utf-8")
        result = fw_probe.probe_file(str(path), str(filelist))
        self.assertTrue(result["ok"])
        self.assertEqual(result["filelist"]["component_name"], "com.huawei.LTN-B19.firmware")
        self.assertEqual(result["filelist"]["version_name"], "7.7.7.7")
        self.assertEqual(result["filelist"]["packageName"], "com.huawei.LTN-B19.firmware")
        self.assertTrue(result["filelist"]["verified"])

    def test_filelist_component_name_falls_back_to_root_component(self):
        data = build_firmware_bytes()
        path = self.write_fixture(data)
        xml = build_multi_filelist_xml(
            [
                {
                    "spath": path.name,
                    "dpath": path.name,
                    "md5": hashlib.md5(data).hexdigest(),
                    "size": len(data),
                    "versionName": "5.5.5.5",
                }
            ],
            component_name="com.huawei.ROOT.firmware",
        )
        filelist = self.tmpdir / "filelist.xml"
        filelist.write_text(xml, encoding="utf-8")
        result = fw_probe.probe_file(str(path), str(filelist))
        self.assertTrue(result["ok"])
        self.assertIsNone(result["filelist"]["packageName"])
        self.assertEqual(result["filelist"]["component_name"], "com.huawei.ROOT.firmware")
        self.assertEqual(result["filelist"]["version_name"], "5.5.5.5")

    def test_filelist_missing_malformed_no_match_invalid_size(self):
        data = build_firmware_bytes()
        path = self.write_fixture(data)
        md5hex = hashlib.md5(data).hexdigest()

        cases = {}
        cases["missing"] = (
            self.tmpdir / "missing.xml",
            "无法读取 filelist.xml",
        )
        malformed = self.tmpdir / "malformed.xml"
        malformed.write_text("<root><file>", encoding="utf-8")
        cases["malformed"] = (malformed, "解析失败")
        no_match = self.tmpdir / "nomatch.xml"
        no_match.write_text(
            build_filelist_xml("other.bin.apk", md5hex, len(data)),
            encoding="utf-8",
        )
        cases["no_match"] = (no_match, "未找到与输入文件")
        bad_size = self.tmpdir / "badsize.xml"
        bad_size.write_text(
            build_filelist_xml(path.name, md5hex, "not-a-number"),
            encoding="utf-8",
        )
        cases["invalid_size"] = (bad_size, "不是十进制整数")

        for name, (filelist_path, expected) in cases.items():
            with self.subTest(case=name):
                result = fw_probe.probe_file(str(path), str(filelist_path))
                self.assertFalse(result["ok"])
                self.assertIsNone(result["filelist"])
                self.assertTrue(any(expected in err for err in result["errors"]), result["errors"])

        # 命令行退出码：缺失 filelist 应返回 1
        proc = run_cli(str(path), "--filelist", str(cases["missing"][0]), "--json")
        self.assertEqual(proc.returncode, 1)
        payload = json.loads(proc.stdout)
        self.assertFalse(payload["ok"])
        self.assertTrue(any("无法读取 filelist.xml" in err for err in payload["errors"]))

    def test_text_output_wording_and_digest_status(self):
        path = self.write_fixture(build_firmware_bytes())
        proc = run_cli(str(path))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("结构解析成功", proc.stdout)
        self.assertIn("unverified", proc.stdout)
        self.assertNotIn("全部校验通过", proc.stdout)

    def test_payload_offset_before_table_fails(self):
        data = bytearray(build_firmware_bytes())
        table_end = 0xB4 + 96
        struct.pack_into("<I", data, 4, table_end - 4)
        path = self.write_fixture(bytes(data))
        with self.assertRaises(fw_probe.ProbeError) as ctx:
            fw_probe.probe_file(str(path))
        self.assertIn("结构不一致", str(ctx.exception))

    def test_invalid_component_label_rejected(self):
        data = bytearray(build_firmware_bytes())
        data[0xB4 + 2] = 0xFF
        path = self.write_fixture(bytes(data))
        with self.assertRaises(fw_probe.ProbeError) as ctx:
            fw_probe.probe_file(str(path))
        self.assertIn("非可打印", str(ctx.exception))

    def test_help(self):
        proc = run_cli("--help")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("usage", proc.stdout.lower())
        self.assertIn("只读", proc.stdout)
        self.assertIn("刷机", proc.stdout)

    def test_cli_json_without_filelist(self):
        path = self.write_fixture(build_firmware_bytes())
        proc = run_cli(str(path), "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertIsNone(result["filelist"])
        self.assertEqual(result["header"]["codename"]["value"], "Latona")
        self.assertEqual(result["component_table"]["entry_count"], 2)


if __name__ == "__main__":
    unittest.main()
