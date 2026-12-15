#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""华为表盘包只读检查器（.hwt / com.huawei.watchface）。

用途：
    只读检查华为 Watch GT2 代际的 .hwt（ZIP）表盘包与裸 com.huawei.watchface
    二进制载荷，核对公开逆向资料中的字段：
      * ZIP 条目、description.xml 的 <screen>/title/author/version 等；
      * com.huawei.watchface 的 16 字节小端头、长度自洽、FAT 范围、8 字节标记；
      * 每个 FAT 图片项的 8 字节图头，以及 BGRA（0x8888）/RGB565（0xF565）
        像素流（32 位字 RLE，标记 0x23456789）的终止位置校验。
    仅依赖 Python 标准库；支持 --json 输出，便于脚本消费。

只读与安全：
    本工具只读输入文件，不写入、不修改、不解压落盘、不联网、不连接设备，
    也不执行刷机/安装动作。图片像素流只计数字数与边界，不分配像素缓冲区，
    任何头部长度、FAT 偏移与 RLE 重复次数都在使用前做边界校验。

用法：
    python3 scripts/hwt_inspect.py <file.hwt|com.huawei.watchface> [--json]
    python3 scripts/hwt_inspect.py --help

大小上限（防止畸形包/解压炸弹耗尽内存）：
    MAX_INPUT_BYTES = 64 MiB      输入 .hwt / 裸二进制文件大小上限
    MAX_DESCRIPTION_BYTES = 4 MiB description.xml 条目解压后大小上限
    MAX_WATCHFACE_BYTES = 64 MiB  com.huawei.watchface 条目解压后大小上限
    超过任一上限都会输出中文错误并以退出码 1 结束，不继续读取或解析该内容。

退出码：
    0：检查完成，未发现结构不一致（警告不影响退出码）；
    1：输入不可读、ZIP 无效、条目超限，或发现结构不一致（长度、FAT、图片流等）。

局限：
    * 尚未用 LTN-B19（GT2 46mm）真实官方 .hwt 样本验证；字段来自公开逆向资料
      （hwt-gt2e、404foundOwO、band9-watchface-generator），见
      reports/2026-12-15-hwt格式核对与检查器.md。
    * 不解析 protobuf 布局段，也不检查布局对图片资源的引用关系。
    * 未知像素格式只报告图头并标记 unverified；RGB565 的 32 位字 RLE 语义
      参照 404foundOwO 文档实现，仍需真实样本复核。
    * 新版 HWHD09 等把 com.huawei.watchface 做成内嵌 ZIP 的包不在支持范围，
      会按长度不自洽报错。
"""

import argparse
import io
import json
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile
import zlib
from pathlib import Path

HEADER_SIZE = 16
MARKER_SIZE = 8
IMAGE_HEADER_SIZE = 8
FAT_ENTRY_SIZE = 8

# 大小上限：官方 GT2 代际 .hwt 上限约 4.5 MB，这里留足余量，同时防止恶意
# ZIP 条目通过高压缩比在解压时耗尽内存。读取 ZIP 条目时按块限长读取，不轻信
# 中央目录里的 file_size 字段。
MAX_INPUT_BYTES = 64 * 1024 * 1024
MAX_DESCRIPTION_BYTES = 4 * 1024 * 1024
MAX_WATCHFACE_BYTES = 64 * 1024 * 1024
READ_CHUNK_SIZE = 1024 * 1024

IMAGE_MAGIC = 0x2345
FMT_BGRA = 0x8888
FMT_RGB565 = 0xF565
RLE_MARKER = 0x23456789
FORMAT_INFO = {
    FMT_BGRA: ("BGRA", 4),
    FMT_RGB565: ("RGB565", 2),
}

GT2_46_SCREEN = "HWHD02"
WATCHFACE_ENTRY = "com.huawei.watchface"
DESCRIPTION_ENTRY = "description.xml"
WANTED_DESC_FIELDS = ("title", "title-cn", "author", "designer", "screen", "version")


class _EntryTooLarge(Exception):
    """ZIP 条目解压后超过对应大小上限。"""


def _new_report():
    return {
        "ok": False,
        "input": {"path": None, "size": None, "container": None},
        "container": None,
        "description": {},
        "entries": [],
        "preview_entries": [],
        # has_watchface 仅表示 ZIP 中存在名为 com.huawei.watchface 的条目；
        # 是否成功读取并解析载荷看 watchface_parsed（裸二进制模式为 True）。
        "has_watchface": False,
        "watchface_parsed": False,
        "version": None,
        "xmllen": None,
        "maplen": None,
        "binlen": None,
        "reserved": None,
        "header_consistent": None,
        "marker": None,
        "marker_offset": None,
        "fat": [],
        "files": [],
        "images": [],
        "warnings": [],
        "errors": [],
    }


def _parse_description(data):
    """解析 description.xml，返回 (字段字典, 警告列表)。"""
    desc = {}
    try:
        root = ET.fromstring(data)
    except (ET.ParseError, ValueError) as exc:
        return desc, [f"description.xml 解析失败：{exc}"]
    for elem in root.iter():
        tag = elem.tag.rsplit("}", 1)[-1] if isinstance(elem.tag, str) else ""
        if tag in WANTED_DESC_FIELDS and tag not in desc:
            text = (elem.text or "").strip()
            if text:
                desc[tag] = text
    return desc, []


def _verify_pixel_stream(stream, expected_words):
    """校验 32 位字 RLE 像素流，返回解码出的字数；不分配像素缓冲区。

    RLE 约定：遇到 32 位字 0x23456789（小端字节 89 67 45 23）时，后接一个
    32 位字 value 和一个 u32le count，表示 value 重复 count 个 32 位字；
    其他 32 位字为字面量。BGRA 每像素恰好 1 个字；RGB565 每 2 像素 1 个字，
    像素字节数不是 4 的倍数时按向上取整的字数计（末字可能含填充）。
    """
    if len(stream) % 4 != 0:
        raise ValueError(f"像素流长度 {len(stream)} 不是 4 的倍数")
    pos = 0
    words = 0
    total = len(stream)
    while pos < total:
        word = struct.unpack_from("<I", stream, pos)[0]
        if word == RLE_MARKER:
            if pos + 12 > total:
                raise ValueError(
                    f"RLE 三元组在偏移 {pos} 处被截断（剩余 {total - pos} 字节）"
                )
            count = struct.unpack_from("<I", stream, pos + 8)[0]
            if count == 0:
                raise ValueError(f"RLE 重复次数为 0（偏移 {pos}）")
            if words + count > expected_words:
                raise ValueError(
                    f"RLE 重复次数越界：已有 {words} 个字，增加 {count}，"
                    f"宽高仅需 {expected_words} 个字"
                )
            words += count
            pos += 12
        else:
            words += 1
            pos += 4
            if words > expected_words:
                raise ValueError(
                    f"字面量像素字越界：已有 {words} 个字，宽高仅需 {expected_words} 个字"
                )
    if words != expected_words:
        raise ValueError(
            f"解码终止位置与 FAT 项 size 不一致：解码得到 {words} 个字，"
            f"宽高需要 {expected_words} 个字"
        )
    return words


def inspect_binary(payload):
    """解析 com.huawei.watchface 二进制载荷，返回只读检查结果字典。"""
    result = {
        "version": None,
        "xmllen": None,
        "maplen": None,
        "binlen": None,
        "reserved": None,
        "header_consistent": None,
        "marker": None,
        "marker_offset": None,
        "fat": [],
        "images": [],
        "warnings": [],
        "errors": [],
    }
    warnings = result["warnings"]
    errors = result["errors"]

    if len(payload) < HEADER_SIZE:
        errors.append(f"载荷仅 {len(payload)} 字节，不足 {HEADER_SIZE} 字节文件头")
        return result

    version, xmllen, maplen, binlen, reserved = struct.unpack_from("<HHIII", payload, 0)
    result.update(
        version=version,
        xmllen=xmllen,
        maplen=maplen,
        binlen=binlen,
        reserved=reserved,
    )

    header_ok = True
    if maplen % FAT_ENTRY_SIZE != 0:
        errors.append(f"maplen={maplen} 不是 {FAT_ENTRY_SIZE} 的倍数，无法按 FAT 项解析")
        header_ok = False
    expected_total = HEADER_SIZE + xmllen + maplen + binlen
    if expected_total != len(payload):
        errors.append(
            f"长度不自洽：16 + xmllen({xmllen}) + maplen({maplen}) + "
            f"binlen({binlen}) = {expected_total}，实际载荷 {len(payload)} 字节"
        )
        header_ok = False
    result["header_consistent"] = header_ok

    if reserved != 0:
        warnings.append(f"reserved 字段为 0x{reserved:08x}（公开样本通常为 0）")
    if version not in (1, 2):
        warnings.append(f"version={version} 不在公开样本常见范围 1/2 内")
    if not header_ok:
        return result

    if binlen < MARKER_SIZE:
        errors.append(f"binlen={binlen} 小于 {MARKER_SIZE}，缺少 8 字节标记")
        result["header_consistent"] = False
        return result

    fat_start = HEADER_SIZE + xmllen
    body_offset = fat_start + maplen
    fat_bytes = payload[fat_start:body_offset]
    body_blob = payload[body_offset:body_offset + binlen]
    result["marker_offset"] = body_offset
    result["marker"] = body_blob[:MARKER_SIZE].hex()

    if maplen == 0:
        warnings.append("FAT 为空，没有任何图片资源")

    for idx in range(maplen // FAT_ENTRY_SIZE):
        off, size = struct.unpack_from("<II", fat_bytes, idx * FAT_ENTRY_SIZE)
        name = f"{idx + 1:03d}"
        result["fat"].append(
            {
                "index": idx,
                "name": name,
                "offset": off,
                "size": size,
                "sentinel": size == 0,
            }
        )

    # 先对范围合法的非哨兵项做重叠检测；重叠属于结构不一致，报错并在图片项上标记。
    valid_ranges = []
    for entry in result["fat"]:
        if entry["sentinel"]:
            continue
        off, size = entry["offset"], entry["size"]
        if off < MARKER_SIZE or size < IMAGE_HEADER_SIZE or off + size > binlen:
            continue
        valid_ranges.append((entry["index"], entry["name"], off, off + size))
    overlap_indices = set()
    valid_ranges.sort(key=lambda item: (item[2], item[3]))
    prev_range = None
    for current in valid_ranges:
        if prev_range is not None and current[2] < prev_range[3]:
            errors.append(
                f"FAT 项 {prev_range[1]} 与 {current[1]} 的图片块范围重叠："
                f"[{prev_range[2]}, {prev_range[3]}) 与 [{current[2]}, {current[3]})"
            )
            overlap_indices.add(prev_range[0])
            overlap_indices.add(current[0])
        if prev_range is None or current[3] > prev_range[3]:
            prev_range = current

    for entry in result["fat"]:
        idx = entry["index"]
        off = entry["offset"]
        size = entry["size"]
        name = entry["name"]
        if entry["sentinel"]:
            continue

        img = {
            "index": idx,
            "name": name,
            "offset": off,
            "size": size,
            "header_size": IMAGE_HEADER_SIZE,
            "magic": None,
            "magic_hex": None,
            "fmt": None,
            "fmt_hex": None,
            "format_name": None,
            "width": None,
            "height": None,
            "pixel_stream_bytes": None,
            "expected_words": None,
            "decoded_words": None,
            "verified": False,
            "unverified": False,
            "error": None,
        }
        result["images"].append(img)
        overlap = idx in overlap_indices
        if overlap:
            img["error"] = f"FAT 项 {name} 的图片块范围与其他 FAT 项重叠"

        range_error = None
        if off < MARKER_SIZE:
            range_error = f"偏移 {off} 小于 {MARKER_SIZE}，落在 8 字节标记区或 body 之外"
        elif size < IMAGE_HEADER_SIZE:
            range_error = f"size={size} 小于图片最小头部 {IMAGE_HEADER_SIZE} 字节"
        elif off + size > binlen:
            range_error = f"范围 [{off}, {off + size}) 超出图片区末尾 binlen={binlen}"
        if range_error:
            msg = f"FAT 项 {name} 越界：{range_error}"
            errors.append(msg)
            img["error"] = msg
            continue

        blob = body_blob[off:off + size]
        magic, fmt, width, height = struct.unpack_from("<4H", blob, 0)
        img.update(
            magic=magic,
            magic_hex=f"0x{magic:04x}",
            fmt=fmt,
            fmt_hex=f"0x{fmt:04x}",
            width=width,
            height=height,
        )
        if magic != IMAGE_MAGIC:
            msg = f"图片 {name} 头部魔数为 0x{magic:04x}，预期 0x{IMAGE_MAGIC:04x}"
            errors.append(msg)
            img["error"] = msg
            continue
        if width == 0 or height == 0:
            msg = f"图片 {name} 宽高非法：{width}x{height}"
            errors.append(msg)
            img["error"] = msg
            continue

        info = FORMAT_INFO.get(fmt)
        if info is None:
            img["unverified"] = True
            warnings.append(
                f"图片 {name} 像素格式 0x{fmt:04x} 未知，仅报告头部并标记 unverified"
            )
            continue

        fmt_name, bytes_per_pixel = info
        img["format_name"] = fmt_name
        stream = blob[IMAGE_HEADER_SIZE:]
        img["pixel_stream_bytes"] = len(stream)
        pixel_bytes = width * height * bytes_per_pixel
        expected_words = (pixel_bytes + 3) // 4
        img["expected_words"] = expected_words
        try:
            decoded_words = _verify_pixel_stream(stream, expected_words)
        except ValueError as exc:
            msg = f"图片 {name}（{width}x{height} {fmt_name}）像素流校验失败：{exc}"
            errors.append(msg)
            img["error"] = msg
            continue
        img["decoded_words"] = decoded_words
        if overlap:
            continue
        img["verified"] = True

    return result


def _apply_binary(report, binary):
    for key in (
        "version",
        "xmllen",
        "maplen",
        "binlen",
        "reserved",
        "header_consistent",
        "marker",
        "marker_offset",
        "fat",
        "images",
    ):
        report[key] = binary[key]
    report["files"] = [
        {
            "index": img["index"],
            "name": img["name"],
            "offset": img["offset"],
            "size": img["size"],
            "fmt": img["fmt"],
            "format_name": img["format_name"],
            "width": img["width"],
            "height": img["height"],
            "verified": img["verified"],
            "unverified": img["unverified"],
            "error": img["error"],
        }
        for img in binary["images"]
    ]
    report["warnings"].extend(binary["warnings"])
    report["errors"].extend(binary["errors"])


def _read_zip_entry_limited(zf, name, limit, label):
    """按块读取 ZIP 条目，解压后超过 limit 字节即抛 _EntryTooLarge。

    不依赖中央目录声明的 file_size，避免伪造头部大小绕过上限。
    """
    chunks = []
    total = 0
    with zf.open(name) as fh:
        while True:
            chunk = fh.read(min(READ_CHUNK_SIZE, limit - total + 1))
            if not chunk:
                break
            total += len(chunk)
            if total > limit:
                raise _EntryTooLarge(
                    f"{label} 解压后超过上限 {limit} 字节，已拒绝读取并跳过解析"
                )
            chunks.append(chunk)
    return b"".join(chunks)


def _inspect_zip(data, report):
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            infos = zf.infolist()
            names = [info.filename for info in infos]
            report["entries"] = [
                {
                    "name": info.filename,
                    "size": info.file_size,
                    "compressed_size": info.compress_size,
                    "is_dir": info.is_dir(),
                }
                for info in infos
            ]
            report["preview_entries"] = [
                name for name in names
                if name.startswith("preview/") and not name.endswith("/")
            ]

            if DESCRIPTION_ENTRY in names:
                try:
                    desc_data = _read_zip_entry_limited(
                        zf, DESCRIPTION_ENTRY, MAX_DESCRIPTION_BYTES, "description.xml"
                    )
                except _EntryTooLarge as exc:
                    report["errors"].append(str(exc))
                except (
                    zipfile.BadZipFile,
                    zlib.error,
                    OSError,
                    RuntimeError,
                    EOFError,
                    NotImplementedError,
                ) as exc:
                    report["errors"].append(f"无法读取 description.xml：{exc}")
                else:
                    desc, desc_warnings = _parse_description(desc_data)
                    report["description"] = desc
                    report["warnings"].extend(desc_warnings)
                    screen = desc.get("screen")
                    if not screen:
                        report["warnings"].append("description.xml 未包含 <screen> 字段")
                    elif screen != GT2_46_SCREEN:
                        report["warnings"].append(
                            f"description.xml 的 <screen> 为 {screen}，"
                            f"与 GT2 46mm 预期 {GT2_46_SCREEN} 不同（仅提示）"
                        )
            else:
                report["warnings"].append("ZIP 缺少 description.xml 条目")

            if not report["preview_entries"]:
                report["warnings"].append("ZIP 缺少 preview/ 预览图条目")

            if WATCHFACE_ENTRY in names:
                # has_watchface 仅表示 ZIP 中存在该条目，不表示读取/解析成功。
                report["has_watchface"] = True
                try:
                    payload = _read_zip_entry_limited(
                        zf,
                        WATCHFACE_ENTRY,
                        MAX_WATCHFACE_BYTES,
                        "com.huawei.watchface",
                    )
                except _EntryTooLarge as exc:
                    report["errors"].append(str(exc))
                except (
                    zipfile.BadZipFile,
                    zlib.error,
                    OSError,
                    RuntimeError,
                    EOFError,
                    NotImplementedError,
                ) as exc:
                    report["errors"].append(f"无法读取 com.huawei.watchface：{exc}")
                else:
                    report["watchface_parsed"] = True
                    _apply_binary(report, inspect_binary(payload))
            else:
                report["has_watchface"] = False
                report["warnings"].append(
                    "ZIP 缺少 com.huawei.watchface 条目，未解析二进制载荷"
                )
    except (
        zipfile.BadZipFile,
        zipfile.LargeZipFile,
        zlib.error,
        OSError,
        RuntimeError,
        NotImplementedError,
        UnicodeDecodeError,
        ValueError,
        EOFError,
    ) as exc:
        if isinstance(exc, UnicodeDecodeError):
            report["errors"].append(
                f"无法读取 ZIP 容器：条目文件名不是合法的 UTF-8（{exc}）"
            )
        else:
            report["errors"].append(f"无法读取 ZIP 容器：{exc}")


def inspect_path(path):
    """只读检查指定文件，返回结果字典（ok 为 False 表示存在错误）。"""
    report = _new_report()
    report["input"]["path"] = str(path)
    file_path = Path(path)
    try:
        stat_result = file_path.stat()
    except OSError as exc:
        report["errors"].append(f"无法读取文件：{exc}")
        return report
    report["input"]["size"] = stat_result.st_size
    if stat_result.st_size > MAX_INPUT_BYTES:
        report["errors"].append(
            f"输入文件过大：{stat_result.st_size} 字节，超过上限 {MAX_INPUT_BYTES} 字节"
        )
        return report
    try:
        with file_path.open("rb") as fh:
            data = fh.read(MAX_INPUT_BYTES + 1)
    except OSError as exc:
        report["errors"].append(f"无法读取文件：{exc}")
        return report
    if len(data) > MAX_INPUT_BYTES:
        report["errors"].append(
            f"输入文件超过上限 {MAX_INPUT_BYTES} 字节，已拒绝读取"
        )
        return report
    report["input"]["size"] = len(data)
    if not data:
        report["errors"].append("文件为空（0 字节）")
        return report

    suffix = file_path.suffix.lower()
    is_zip = suffix == ".hwt" or data[:2] == b"PK"
    if is_zip:
        report["input"]["container"] = "hwt"
        report["container"] = "hwt"
        _inspect_zip(data, report)
    else:
        report["input"]["container"] = "raw"
        report["container"] = "raw"
        report["watchface_parsed"] = True
        _apply_binary(report, inspect_binary(data))
    report["ok"] = not report["errors"]
    return report


def format_report_text(report):
    """把结果字典渲染为中文文本报告。"""
    lines = []
    inp = report["input"]
    lines.append(f"文件: {inp['path']}")
    container = inp.get("container")
    container_label = {"hwt": ".hwt (ZIP 容器)", "raw": "裸 com.huawei.watchface"}.get(
        container, "未知（读取失败）"
    )
    size = inp.get("size")
    lines.append(f"容器: {container_label}  大小: {size if size is not None else '?'} 字节")

    if report["entries"]:
        lines.append(f"[ZIP 条目]（{len(report['entries'])} 项）")
        for entry in report["entries"]:
            kind = "目录" if entry["is_dir"] else "文件"
            lines.append(
                f"  {entry['name']}  {kind}  size={entry['size']}  "
                f"compressed={entry['compressed_size']}"
            )

    if report["description"]:
        lines.append("[description.xml]")
        for key in WANTED_DESC_FIELDS:
            if key in report["description"]:
                lines.append(f"  {key}: {report['description'][key]}")

    if report["version"] is not None:
        lines.append("[二进制头]")
        lines.append(f"  version: {report['version']}")
        lines.append(f"  xmllen: {report['xmllen']}")
        lines.append(f"  maplen: {report['maplen']}（{len(report['fat'])} 项 FAT）")
        lines.append(f"  binlen: {report['binlen']}")
        lines.append(f"  reserved: {report['reserved']}")
        consistent = report.get("header_consistent")
        lines.append(f"  长度/对齐自洽: {'是' if consistent else '否'}")
        if report["marker"] is not None:
            lines.append(
                f"  8 字节标记 (marker): {report['marker']}"
                f"（偏移 {report['marker_offset']}）"
            )

    if report["fat"]:
        lines.append(f"[FAT / 图片]（{len(report['fat'])} 项）")
        images_by_index = {img["index"]: img for img in report["images"]}
        for entry in report["fat"]:
            if entry["sentinel"]:
                lines.append(
                    f"  #{entry['name']} offset={entry['offset']} size=0 哨兵项（跳过）"
                )
                continue
            img = images_by_index.get(entry["index"])
            if img is None:
                lines.append(
                    f"  #{entry['name']} offset={entry['offset']} size={entry['size']} 未解析"
                )
                continue
            if img["error"]:
                lines.append(
                    f"  #{entry['name']} offset={img['offset']} size={img['size']} "
                    f"错误: {img['error']}"
                )
                continue
            header = (
                f"  #{entry['name']} offset={img['offset']} size={img['size']} "
                f"magic={img['magic_hex']} fmt={img['fmt_hex']}"
                f"({img['format_name'] or 'unknown'}) {img['width']}x{img['height']}"
            )
            if img["unverified"]:
                header += "  unverified（未校验像素流）"
            elif img["verified"]:
                header += (
                    f"  verified（{img['decoded_words']} 个 32 位字，"
                    f"像素流 {img['pixel_stream_bytes']} 字节）"
                )
            else:
                header += "  unverified"
            lines.append(header)

    if report["warnings"]:
        lines.append(f"[警告]（{len(report['warnings'])} 条）")
        for warning in report["warnings"]:
            lines.append(f"  - {warning}")
    if report["errors"]:
        lines.append(f"[错误]（{len(report['errors'])} 条）")
        for error in report["errors"]:
            lines.append(f"  - {error}")

    lines.append(
        "结论: " + ("通过（未发现结构不一致）" if report["ok"] else "发现问题，见上方错误")
    )
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=(
            "华为表盘包只读检查器：检查 .hwt 或裸 com.huawei.watchface 的容器、"
            "description.xml、16 字节头、FAT、8 字节标记与图片像素流。"
            "只读输入文件，不修改、不写盘、不联网。"
        ),
        epilog=(
            "退出码：0 表示未发现结构不一致（警告不影响）；"
            "1 表示读取失败、条目超限或发现结构不一致。\n"
            f"大小上限：输入文件 {MAX_INPUT_BYTES} 字节；"
            f"description.xml 解压后 {MAX_DESCRIPTION_BYTES} 字节；"
            f"com.huawei.watchface 解压后 {MAX_WATCHFACE_BYTES} 字节。\n"
            "局限：未用 LTN-B19 真实官方样本验证；不解析 protobuf 布局；"
            "未知像素格式仅报告头部并标记 unverified；"
            "has_watchface 仅表示 ZIP 中存在该条目。"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("file", help="待检查的 .hwt 或裸 com.huawei.watchface 文件")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出检查结果")
    args = parser.parse_args(argv)

    report = inspect_path(args.file)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_report_text(report))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
