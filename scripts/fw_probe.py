#!/usr/bin/env python3
"""fw_probe.py — 华为 Watch GT2 固件候选包 `.bin.apk` 离线只读探针

用途
  对华为 Watch GT 2（LTN-B19，代号 Latona）候选固件包 `.bin.apk` 做离线
  静态取证：计算文件大小/MD5/SHA-256，读取并解析头部已知字段（代号、版本、
  构建日期/时间）与组件表，统计载荷熵、检查标准容器特征，并可选核对
  `filelist.xml` 中声明的 MD5 与大小。输出可用 `--json` 供机器解析。

只读保证
  本脚本只以 "rb" 模式打开输入文件做 seek/read，不修改、不重命名、不复制输入，
  不执行样本中的任何代码，不联网，不刷机，不生成可刷写镜像。
  任何解析结果都不构成固件真实性、完整性或可刷性的证明；MD5 仅用于传输完整性。

来源可信度警示
  本地公开候选包（cnoim/ltn_b19_1_0_13_20）来源可信度低：仓库描述写 LTN-B29，
  组件名却为 com.huawei.LTN-B19.firmware，且无独立官方哈希对照。
  仅用于离线格式研究与哈希记录，严禁据此刷机或安装到设备。

依赖
  仅 Python 3 标准库（argparse、collections、hashlib、json、math、os、struct、sys、
  xml.etree.ElementTree）。

用法
  python3 scripts/fw_probe.py <Latona_...bin.apk>
  python3 scripts/fw_probe.py <...bin.apk> --filelist filelist.xml --json

退出码
  0  结构解析成功；若提供 --filelist，则其声明的 MD5 与大小均与实际文件一致
  1  解析失败、结构不一致、截断，或 --filelist 解析/匹配/MD5/大小校验不一致
  2  命令行参数错误（argparse）

注意
  组件表 32 字节摘要字段的算法尚未确认；与连续切片 SHA-256 的比较结果仅作参考
  （JSON 中 digest_status=unverified），不代表固件完整性校验通过。
  退出码 0 也不代表固件真实、可信或可刷。

防畸形输入上限
  组件表最多 1024 项（49152 字节），超过即报错拒绝解析；
  表尾间隙只读取最多 64 字节预览（JSON 中 gap.size 为真实大小，preview_size/truncated 标明截断）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import struct
import sys
import xml.etree.ElementTree as ET
from collections import Counter

# 头部固定布局（由本地候选样本 1.0.13.20 的字节证据确认到的位置）
HEADER_SIZE = 0xB0
TABLE_HEADER_OFFSET = 0xB0
TABLE_HEADER_SIZE = 4
TABLE_START_OFFSET = 0xB4
ENTRY_SIZE = 48
PADDING_SEGMENT_SIZE = 4 * 1024 * 1024
MAX_GAP_PREVIEW = 64
# 防御畸形头：u16 表长度最大 65535，这里限制到 1024 项（49152 字节）
MAX_TABLE_BYTES = 1024 * ENTRY_SIZE

WARNING_TEXT = (
    "只读静态解析，不修改输入、不执行样本代码、不刷机；"
    "候选包来源可信度低（仓库描述 LTN-B29 vs 组件名 LTN-B19，无独立官方哈希对照），"
    "结果不能证明固件真实性或可刷性。"
)

CONTAINER_SIGNATURES = {
    "zip_local_file": bytes.fromhex("504b0304"),
    "gzip": bytes.fromhex("1f8b08"),
    "zlib_78_9c": bytes.fromhex("789c"),
    "zlib_78_da": bytes.fromhex("78da"),
    "xz": bytes.fromhex("fd377a585a00"),
    "zstd": bytes.fromhex("28b52ffd"),
    "lzma_alone": bytes.fromhex("5d00008000"),
    "lz4_frame": bytes.fromhex("04224d18"),
    "elf": bytes.fromhex("7f454c46"),
}


class ProbeError(Exception):
    """解析或校验失败；消息面向使用者，包含实际字节证据。"""


def _hex_span(data: bytes) -> str:
    return " ".join(f"{b:02x}" for b in data)


def _entropy_from_counts(counts: Counter) -> float:
    total = sum(counts.values())
    if not total:
        return 0.0
    entropy = 0.0
    for count in counts.values():
        p = count / total
        entropy -= p * math.log2(p)
    return round(entropy, 6)


def _read_cstr_field(raw: bytes, offset: int, field_size: int, field_name: str) -> str:
    """读取 NUL 结尾的可打印 ASCII 字符串字段；失败时给出 offset 与原始 hex。"""
    if len(raw) != field_size:
        raise ProbeError(
            f"{field_name} 字段读取不完整: offset={offset:#x} 期望 {field_size} 字节，实际 {len(raw)} 字节"
        )
    nul = raw.find(b"\x00")
    if nul < 0:
        raise ProbeError(
            f"{field_name} 字段在 {field_size} 字节内缺少 NUL 终止符: offset={offset:#x} raw={_hex_span(raw)}"
        )
    content = raw[:nul]
    if not content:
        raise ProbeError(f"{field_name} 字段为空: offset={offset:#x} raw={_hex_span(raw)}")
    for pos, byte in enumerate(content):
        if byte < 0x20 or byte > 0x7E:
            raise ProbeError(
                f"{field_name} 字段含非可打印字节 0x{byte:02x} (offset={offset + pos:#x}): raw={_hex_span(raw)}"
            )
    return content.decode("ascii")


def _decode_label(raw: bytes, entry_index: int) -> str:
    """组件表 10 字节标签：NUL 填充/结尾的 ASCII；拒绝非可打印内容。"""
    stripped = raw.rstrip(b"\x00")
    if not stripped:
        raise ProbeError(f"组件表第 {entry_index} 项标签为空: raw={_hex_span(raw)}")
    nul = stripped.find(b"\x00")
    if nul >= 0:
        raise ProbeError(
            f"组件表第 {entry_index} 项标签在 NUL 后仍有非零字节: raw={_hex_span(raw)}"
        )
    for pos, byte in enumerate(stripped):
        if byte < 0x20 or byte > 0x7E:
            raise ProbeError(
                f"组件表第 {entry_index} 项标签含非可打印字节 0x{byte:02x} (字段内偏移 {pos}): raw={_hex_span(raw)}"
            )
    return stripped.decode("ascii")


def _file_digests(path: str) -> tuple[int, str, str]:
    md5 = hashlib.md5()
    sha256 = hashlib.sha256()
    size = 0
    try:
        with open(path, "rb") as handle:
            while True:
                chunk = handle.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                md5.update(chunk)
                sha256.update(chunk)
    except OSError as exc:
        raise ProbeError(f"无法读取文件 {path!r}: {exc}") from exc
    return size, md5.hexdigest(), sha256.hexdigest()


def _slice_sha256(handle, offset: int, length: int) -> str:
    handle.seek(offset)
    digest = hashlib.sha256()
    remaining = length
    while remaining > 0:
        chunk = handle.read(min(1024 * 1024, remaining))
        if not chunk:
            raise ProbeError(
                f"读取组件切片时提前遇到文件末尾: offset={offset:#x} 需要 {length} 字节，缺 {remaining} 字节"
            )
        digest.update(chunk)
        remaining -= len(chunk)
    return digest.hexdigest()


def _payload_entropy_and_segments(handle, offset: int, length: int, segment_size: int = PADDING_SEGMENT_SIZE):
    """全量扫描载荷区并计算熵；同时按 4 MiB 分段给出熵剖面。"""
    handle.seek(offset)
    remaining = length
    position = offset
    total_counts = Counter()
    segments = []
    while remaining > 0:
        chunk = handle.read(min(segment_size, remaining))
        if not chunk:
            raise ProbeError(
                f"读取载荷时提前遇到文件末尾: offset={offset:#x} 需要 {length} 字节"
            )
        counts = Counter(chunk)
        total_counts.update(counts)
        segments.append(
            {
                "offset": position,
                "offset_hex": f"{position:#x}",
                "length": len(chunk),
                "entropy": _entropy_from_counts(counts),
            }
        )
        position += len(chunk)
        remaining -= len(chunk)
    return _entropy_from_counts(total_counts), segments


def _tail_stats(handle, offset: int, length: int) -> dict:
    handle.seek(offset)
    digest = hashlib.sha256()
    counts = Counter()
    preview = b""
    remaining = length
    while remaining > 0:
        chunk = handle.read(min(1024 * 1024, remaining))
        if not chunk:
            raise ProbeError(f"读取尾部块时提前遇到文件末尾: offset={offset:#x}")
        if len(preview) < 32:
            preview += chunk[: 32 - len(preview)]
        counts.update(chunk)
        digest.update(chunk)
        remaining -= len(chunk)
    return {
        "offset": offset,
        "offset_hex": f"{offset:#x}",
        "size": length,
        "sha256": digest.hexdigest(),
        "entropy": _entropy_from_counts(counts),
        "preview_hex": preview.hex(),
    }


def _container_hints(file_start: bytes, payload_start: bytes) -> dict:
    def matches(prefix: bytes) -> list[str]:
        return [name for name, signature in CONTAINER_SIGNATURES.items() if prefix.startswith(signature)]

    return {
        "file_start_hex": file_start.hex(),
        "payload_start_hex": payload_start.hex(),
        "matched_at_file_start": matches(file_start),
        "matched_at_payload_start": matches(payload_start),
        "checked_signatures": {name: sig.hex() for name, sig in CONTAINER_SIGNATURES.items()},
        "note": "仅检查文件起点与载荷起点的标准容器魔数，未做全文件穷举扫描",
    }


def _parse_filelist(filelist_path: str, input_path: str, actual_md5: str, actual_size: int) -> dict:
    try:
        tree = ET.parse(filelist_path)
    except OSError as exc:
        raise ProbeError(f"无法读取 filelist.xml {filelist_path!r}: {exc}") from exc
    except ET.ParseError as exc:
        raise ProbeError(f"filelist.xml 解析失败 {filelist_path!r}: {exc}") from exc

    root = tree.getroot()
    files = []
    for file_elem in root.iter("file"):
        item = {}
        for child in file_elem:
            item[child.tag] = (child.text or "").strip()
        files.append(item)

    root_component_name = None
    for component_elem in root.iter("component"):
        for name_elem in component_elem.findall("name"):
            text = (name_elem.text or "").strip()
            if text:
                root_component_name = text
                break
        if root_component_name:
            break

    if not files:
        raise ProbeError(f"filelist.xml 中没有 <file> 条目: {filelist_path!r}")

    basename = os.path.basename(input_path)
    matched = None
    for item in files:
        spath = item.get("spath", "")
        dpath = item.get("dpath", "")
        if os.path.basename(spath) == basename or os.path.basename(dpath) == basename:
            matched = item
            break
    if matched is None:
        raise ProbeError(
            f"filelist.xml 中未找到与输入文件 {basename!r} 匹配的 spath/dpath 条目"
            f"（共 {len(files)} 个 <file>）"
        )

    # 版本与包名必须取匹配条目的字段；包名缺失时回退到根级 <component><name>
    matched_package = matched.get("packageName") or None
    component_name = matched_package or root_component_name
    component_version = matched.get("versionName") or None

    declared_md5_raw = matched.get("md5", "")
    if not declared_md5_raw:
        raise ProbeError(f"filelist.xml 条目缺少 md5 字段: {matched.get('spath')!r}")
    declared_md5 = declared_md5_raw.strip().lower()
    declared_size_raw = matched.get("size", "")
    try:
        declared_size = int(declared_size_raw, 10)
    except ValueError as exc:
        raise ProbeError(
            f"filelist.xml 条目 size 不是十进制整数: {declared_size_raw!r}"
        ) from exc

    md5_match = declared_md5 == actual_md5.lower()
    size_match = declared_size == actual_size
    return {
        "path": filelist_path,
        "component_name": component_name,
        "version_name": component_version,
        "matched_spath": matched.get("spath"),
        "matched_dpath": matched.get("dpath"),
        "packageName": matched_package,
        "declared_versionName": component_version,
        "declared_md5": declared_md5,
        "actual_md5": actual_md5.lower(),
        "md5_match": md5_match,
        "declared_size": declared_size,
        "actual_size": actual_size,
        "size_match": size_match,
        "verified": bool(md5_match and size_match),
    }


def probe_file(path: str, filelist_path: str | None = None) -> dict:
    """只读解析单个 .bin.apk；失败时抛出 ProbeError。"""
    if not os.path.isfile(path):
        raise ProbeError(f"输入不是文件或不存在: {path!r}")

    size, md5hex, sha256hex = _file_digests(path)

    if size < TABLE_START_OFFSET:
        raise ProbeError(
            f"文件过短: {size} 字节，至少需要 {TABLE_START_OFFSET} 字节才能包含头部与组件表头"
        )

    with open(path, "rb") as handle:
        header = handle.read(HEADER_SIZE)
        if len(header) != HEADER_SIZE:
            raise ProbeError(
                f"读取头部失败: 期望 {HEADER_SIZE} 字节，实际 {len(header)} 字节"
            )

        magic, header_word_0x02, payload_offset, header_word_0x08 = struct.unpack_from(
            "<HHII", header, 0
        )
        if magic != 1:
            raise ProbeError(
                f"头部 magic 不匹配: offset=0x0 期望 0x0001 (raw=0100)，"
                f"实际 0x{magic:04x} (raw={_hex_span(header[0:2])})"
            )
        codename = _read_cstr_field(header[0x0C:0x0C + 64], 0x0C, 64, "代号 codename")
        version = _read_cstr_field(header[0x4C:0x4C + 64], 0x4C, 64, "版本 version")
        unknown_0x8c_values = struct.unpack_from("<HH", header, 0x8C)
        build_date = _read_cstr_field(header[0x90:0x90 + 16], 0x90, 16, "构建日期")
        build_time = _read_cstr_field(header[0xA0:0xA0 + 16], 0xA0, 16, "构建时间")

        table_header = handle.read(TABLE_HEADER_SIZE)
        if len(table_header) != TABLE_HEADER_SIZE:
            raise ProbeError(
                f"读取组件表头失败: offset=0xb0 期望 {TABLE_HEADER_SIZE} 字节，实际 {len(table_header)} 字节"
            )
        unknown_0xb0, table_bytes = struct.unpack("<HH", table_header)
        if table_bytes == 0 or table_bytes % ENTRY_SIZE != 0:
            raise ProbeError(
                f"组件表字节数非法: offset=0xb2 value={table_bytes} (raw={_hex_span(table_header[2:4])})，"
                f"必须为非零且为 {ENTRY_SIZE} 的整数倍"
            )
        if table_bytes > MAX_TABLE_BYTES:
            raise ProbeError(
                f"组件表过大: offset=0xb2 value={table_bytes} 超过上限 {MAX_TABLE_BYTES} "
                f"({MAX_TABLE_BYTES // ENTRY_SIZE} 项 × {ENTRY_SIZE} 字节)，拒绝解析"
            )
        table_end = TABLE_START_OFFSET + table_bytes
        if table_end > size:
            raise ProbeError(
                f"组件表超出文件末尾: 表范围 0x{TABLE_START_OFFSET:x}..0x{table_end:x} "
                f"({table_end} 字节)，文件仅 {size} 字节"
            )
        if payload_offset < table_end:
            raise ProbeError(
                f"结构不一致: 头部 0x04 载荷偏移 {payload_offset} (0x{payload_offset:x}) "
                f"早于组件表末尾 {table_end} (0x{table_end:x})"
            )
        if payload_offset > size:
            raise ProbeError(
                f"结构不一致: 头部 0x04 载荷偏移 {payload_offset} (0x{payload_offset:x}) "
                f"超出文件大小 {size}"
            )

        gap_size = payload_offset - table_end
        # 只读取预览上限，避免畸形/稀疏文件声明的巨大间隙触发一次性内存分配
        gap_preview_size = min(gap_size, MAX_GAP_PREVIEW)
        handle.seek(table_end)
        gap_preview = handle.read(gap_preview_size)
        if len(gap_preview) != gap_preview_size:
            raise ProbeError(
                f"读取组件表与载荷间隙失败: offset={table_end:#x} 期望 {gap_preview_size} 字节，"
                f"实际 {len(gap_preview)} 字节"
            )
        gap_truncated = gap_size > gap_preview_size

        handle.seek(TABLE_START_OFFSET)
        table_raw = handle.read(table_bytes)
        if len(table_raw) != table_bytes:
            raise ProbeError(
                f"读取组件表失败: offset={TABLE_START_OFFSET:#x} 期望 {table_bytes} 字节，实际 {len(table_raw)} 字节"
            )

        entry_count = table_bytes // ENTRY_SIZE
        entries = []
        inferred_offset = payload_offset
        total_component_size = 0
        for index in range(entry_count):
            raw_entry = table_raw[index * ENTRY_SIZE:(index + 1) * ENTRY_SIZE]
            entry_id = struct.unpack_from("<H", raw_entry, 0)[0]
            label = _decode_label(raw_entry[2:12], index)
            entry_size = struct.unpack_from("<I", raw_entry, 12)[0]
            digest = raw_entry[16:48]
            entry_offset = inferred_offset
            slice_sha256 = None
            digest_match = None
            if entry_offset + entry_size <= size:
                slice_sha256 = _slice_sha256(handle, entry_offset, entry_size)
                digest_match = bytes.fromhex(slice_sha256) == digest
            entries.append(
                {
                    "index": index,
                    "id": entry_id,
                    "id_hex": f"0x{entry_id:02x}",
                    "label": label,
                    "size": entry_size,
                    "digest_hex": digest.hex(),
                    "inferred_offset": entry_offset,
                    "inferred_offset_hex": f"{entry_offset:#x}",
                    "offset_is_inferred": True,
                    "slice_sha256": slice_sha256,
                    "digest_matches_sha256": digest_match,
                }
            )
            inferred_offset += entry_size
            total_component_size += entry_size

        if total_component_size > size - payload_offset:
            raise ProbeError(
                f"组件表大小之和超出文件末尾: 组件合计 {total_component_size} 字节，"
                f"载荷区仅 {size - payload_offset} 字节 (payload_offset=0x{payload_offset:x}, file_size={size})"
            )
        trailing_offset = payload_offset + total_component_size
        trailing_size = size - trailing_offset

        payload_entropy, payload_segments = _payload_entropy_and_segments(
            handle, payload_offset, size - payload_offset
        )
        tail = _tail_stats(handle, trailing_offset, trailing_size) if trailing_size else None

        handle.seek(0)
        file_start = handle.read(16)
        handle.seek(payload_offset)
        payload_start = handle.read(16)

    result = {
        "tool": "fw_probe.py",
        "read_only": True,
        "warning": WARNING_TEXT,
        "input": {
            "path": path,
            "size": size,
            "md5": md5hex,
            "sha256": sha256hex,
        },
        "header": {
            "fields": [
                {
                    "offset": 0x00,
                    "offset_hex": "0x00",
                    "size": 2,
                    "type": "u16",
                    "value": magic,
                    "raw_hex": _hex_span(header[0:2]),
                    "meaning": "magic (observed format marker 0x0001; not independently documented)",
                },
                {
                    "offset": 0x02,
                    "offset_hex": "0x02",
                    "size": 2,
                    "type": "u16",
                    "value": header_word_0x02,
                    "raw_hex": _hex_span(header[2:4]),
                    "meaning": "unknown",
                },
                {
                    "offset": 0x04,
                    "offset_hex": "0x04",
                    "size": 4,
                    "type": "u32",
                    "value": payload_offset,
                    "raw_hex": _hex_span(header[4:8]),
                    "meaning": "payload offset (validated: >= table end and <= file size)",
                },
                {
                    "offset": 0x08,
                    "offset_hex": "0x08",
                    "size": 4,
                    "type": "u32",
                    "value": header_word_0x08,
                    "raw_hex": _hex_span(header[8:12]),
                    "meaning": "unknown",
                },
            ],
            "codename": {
                "offset": 0x0C,
                "offset_hex": "0x0c",
                "field_size": 64,
                "value": codename,
            },
            "version": {
                "offset": 0x4C,
                "offset_hex": "0x4c",
                "field_size": 64,
                "value": version,
            },
            "unknown_0x8c": {
                "offset": 0x8C,
                "offset_hex": "0x8c",
                "size": 4,
                "raw_hex": _hex_span(header[0x8C:0x90]),
                "u16_values": list(unknown_0x8c_values),
                "meaning": "unknown",
            },
            "build_date": {
                "offset": 0x90,
                "offset_hex": "0x90",
                "field_size": 16,
                "value": build_date,
            },
            "build_time": {
                "offset": 0xA0,
                "offset_hex": "0xa0",
                "field_size": 16,
                "value": build_time,
            },
        },
        "component_table": {
            "header": {
                "unknown_0xb0": {
                    "offset": 0xB0,
                    "offset_hex": "0xb0",
                    "size": 2,
                    "type": "u16",
                    "value": unknown_0xb0,
                    "raw_hex": _hex_span(table_header[0:2]),
                    "meaning": "unknown",
                },
                "table_bytes": {
                    "offset": 0xB2,
                    "offset_hex": "0xb2",
                    "size": 2,
                    "type": "u16",
                    "value": table_bytes,
                    "raw_hex": _hex_span(table_header[2:4]),
                    "meaning": "component table byte length; equals entry_count * 48",
                },
            },
            "entries_offset": TABLE_START_OFFSET,
            "entries_offset_hex": f"0x{TABLE_START_OFFSET:x}",
            "entry_size": ENTRY_SIZE,
            "entry_count": entry_count,
            "table_end": table_end,
            "table_end_hex": f"0x{table_end:x}",
            "digest_status": "unverified",
            "digest_algorithm": "unknown",
            "entry_layout": {
                "0": "u16 id",
                "2": "10-byte NUL-padded ASCII label (component name or version string; exact meaning unknown)",
                "12": "u32 size (sum equals payload component bytes; size semantics inferred from byte layout)",
                "16": "32-byte digest/hash (algorithm unknown; compared against SHA-256 of contiguous slice)",
            },
            "notes": [
                "offset 按表顺序从 payload offset 连续推进推断，非头部直接给出的字段",
                "digest 与连续切片 SHA-256 不一致时仅记录事实，不判定文件损坏（摘要算法未确认）",
                "digest_status=unverified：摘要比较仅供参考，不构成完整性校验",
            ],
            "entries": entries,
        },
        "gap_between_table_and_payload": {
            "offset": table_end,
            "offset_hex": f"0x{table_end:x}",
            "size": gap_size,
            "preview_size": len(gap_preview),
            "preview_limit": MAX_GAP_PREVIEW,
            "truncated": gap_truncated,
            "raw_hex": gap_preview.hex(),
            "meaning": "unknown",
        },
        "payload": {
            "offset": payload_offset,
            "offset_hex": f"0x{payload_offset:x}",
            "size": size - payload_offset,
            "components_total_size": total_component_size,
            "trailing_size": trailing_size,
            "trailing_offset": trailing_offset,
            "trailing_offset_hex": f"0x{trailing_offset:x}",
            "entropy_full": payload_entropy,
            "entropy_segments": payload_segments,
            "container_hints": _container_hints(file_start, payload_start),
            "tail": tail,
            "tail_note": (
                "组件表大小之和之后仍有非零尾部块；含义未确认，长度 256 字节与 RSA-2048 签名长度一致但无证据"
                if trailing_size == 256
                else "组件表大小之和之后的尾部块含义未确认"
                if trailing_size
                else "无尾部剩余字节"
            ),
        },
        "filelist": None,
        "errors": [],
        "ok": True,
    }

    if filelist_path is not None:
        try:
            filelist_info = _parse_filelist(filelist_path, path, md5hex, size)
        except ProbeError as exc:
            result["errors"].append(str(exc))
            result["ok"] = False
        else:
            result["filelist"] = filelist_info
            if not filelist_info["verified"]:
                if not filelist_info["md5_match"]:
                    result["errors"].append(
                        f"filelist MD5 不一致: 声明 {filelist_info['declared_md5']}，实际 {filelist_info['actual_md5']}"
                    )
                if not filelist_info["size_match"]:
                    result["errors"].append(
                        f"filelist 大小不一致: 声明 {filelist_info['declared_size']}，实际 {filelist_info['actual_size']}"
                    )
                result["ok"] = False

    return result


def _print_text(result: dict) -> None:
    inp = result["input"]
    print("== fw_probe 只读解析结果 ==")
    print(f"输入: {inp['path']}")
    print(f"大小: {inp['size']} 字节")
    print(f"MD5:    {inp['md5']}")
    print(f"SHA256: {inp['sha256']}")
    hdr = result["header"]
    print("\n[头部]")
    for field in hdr["fields"]:
        print(
            f"  {field['offset_hex']} {field['type']}: {field['value']} "
            f"(raw={field['raw_hex']}, {field['meaning']})"
        )
    print(f"  代号   @{hdr['codename']['offset_hex']}: {hdr['codename']['value']}")
    print(f"  版本   @{hdr['version']['offset_hex']}: {hdr['version']['value']}")
    print(f"  构建日期 @{hdr['build_date']['offset_hex']}: {hdr['build_date']['value']}")
    print(f"  构建时间 @{hdr['build_time']['offset_hex']}: {hdr['build_time']['value']}")
    unk = hdr["unknown_0x8c"]
    print(
        f"  {unk['offset_hex']} unknown (raw={unk['raw_hex']}, u16={unk['u16_values']})"
    )

    table = result["component_table"]
    print("\n[组件表]")
    print(
        f"  表头 @{table['header']['unknown_0xb0']['offset_hex']}: "
        f"u16={table['header']['unknown_0xb0']['value']} (unknown, "
        f"raw={table['header']['unknown_0xb0']['raw_hex']}); "
        f"table_bytes={table['header']['table_bytes']['value']} @{table['header']['table_bytes']['offset_hex']}"
    )
    print(
        f"  条目: {table['entry_count']} 项 × {table['entry_size']} 字节，"
        f"范围 0x{table['entries_offset']:x}..0x{table['table_end']:x}"
    )
    print("  摘要状态: unverified（摘要算法未确认；sha256 比较仅供参照，不构成完整性校验）")
    for entry in table["entries"]:
        digest_flag = "n/a" if entry["digest_matches_sha256"] is None else str(entry["digest_matches_sha256"]).lower()
        print(
            f"  #{entry['index']:02d} id={entry['id_hex']:>4s} label={entry['label']:<10s} "
            f"size={entry['size']:<9d} offset={entry['inferred_offset_hex']:<10s} "
            f"digest_sha256_match={digest_flag}"
        )
    gap = result["gap_between_table_and_payload"]
    gap_note = "截断预览" if gap["truncated"] else "完整"
    print(
        f"  表尾到载荷间隙 @{gap['offset_hex']} size={gap['size']} "
        f"preview_size={gap['preview_size']} truncated={str(gap['truncated']).lower()} "
        f"raw_preview={gap['raw_hex']} ({gap_note}，unknown)"
    )

    payload = result["payload"]
    print("\n[载荷]")
    print(
        f"  起点 {payload['offset_hex']} ({payload['offset']} 字节)，"
        f"载荷区 {payload['size']} 字节，组件合计 {payload['components_total_size']} 字节，"
        f"尾部剩余 {payload['trailing_size']} 字节"
    )
    print(f"  全载荷熵: {payload['entropy_full']:.4f} ({len(payload['entropy_segments'])} 段)")
    if payload["entropy_segments"]:
        vals = [s["entropy"] for s in payload["entropy_segments"]]
        print(f"  分段熵范围: {min(vals):.4f} .. {max(vals):.4f}")
    hints = payload["container_hints"]
    print(
        f"  容器特征: 文件起点 {hints['matched_at_file_start'] or '无'}，"
        f"载荷起点 {hints['matched_at_payload_start'] or '无'}"
    )
    if payload["tail"]:
        tail = payload["tail"]
        print(
            f"  尾部块 @{tail['offset_hex']} size={tail['size']} entropy={tail['entropy']:.4f} "
            f"sha256={tail['sha256']} preview={tail['preview_hex']}"
        )
    print(f"  说明: {payload['tail_note']}")

    if result["filelist"] is not None:
        fl = result["filelist"]
        print("\n[filelist.xml 对照]")
        print(f"  组件: {fl['component_name']}  版本: {fl['version_name']}")
        print(
            f"  声明 MD5: {fl['declared_md5']}  实际: {fl['actual_md5']}  "
            f"匹配: {fl['md5_match']}"
        )
        print(
            f"  声明大小: {fl['declared_size']}  实际: {fl['actual_size']}  "
            f"匹配: {fl['size_match']}"
        )

    if result["errors"]:
        print("\n[错误]")
        for err in result["errors"]:
            print(f"  - {err}")
    else:
        if result["filelist"] is not None:
            print("\n结果: 结构解析成功；filelist 声明 MD5/大小一致（摘要比较仅供参考，非完整性校验）")
        else:
            print("\n结果: 结构解析成功（未提供 filelist；摘要比较仅供参考，非完整性校验）")


def _error_payload(message: str) -> dict:
    return {
        "tool": "fw_probe.py",
        "read_only": True,
        "ok": False,
        "error": message,
        "errors": [message],
        "warning": WARNING_TEXT,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "华为 Watch GT2 候选固件 .bin.apk 离线只读探针：解析头部/组件表、"
            "计算哈希与载荷熵并可选核对 filelist.xml。只读取、不修改、不刷机。"
            "退出码 0 表示结构解析成功且（如提供 --filelist）声明 MD5/大小一致；"
            "组件摘要比较仅供参考（算法未确认），不代表完整性校验通过。"
        ),
        epilog=(
            "警示：候选包来源可信度低，结果仅用于离线格式研究，严禁据此刷机。"
        ),
    )
    parser.add_argument("file", help="待解析的 .bin.apk 文件路径（只读）")
    parser.add_argument(
        "--filelist",
        metavar="FILELIST_XML",
        default=None,
        help="可选：与之对应的 filelist.xml 路径，用于校验声明 MD5/size",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="以 JSON 输出解析结果（机器可解析）",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = probe_file(args.file, args.filelist)
    except ProbeError as exc:
        if args.json:
            print(json.dumps(_error_payload(str(exc)), ensure_ascii=False, indent=2))
        else:
            print(f"错误: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        _print_text(result)
        if result["errors"]:
            for err in result["errors"]:
                print(f"错误: {err}", file=sys.stderr)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
