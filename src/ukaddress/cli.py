"""命令行入口：``ukaddress detect|parse|postcode``。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .detector import detect_addresses, redact_addresses
from .parser import parse_address
from .postcode import InvalidPostcodeError, parse_postcode

_FIELD_LABELS = {
    "sub_building": "单元/楼层",
    "po_box": "邮政信箱",
    "building_name": "建筑名称",
    "building_number": "门牌号",
    "street": "街道",
    "locality": "片区",
    "town": "城镇",
    "county": "郡",
    "postcode": "邮编",
    "country": "国家/地区",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ukaddress", description="英国地址检测工具")
    parser.add_argument("--version", action="version", version=f"ukaddress {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    detect = commands.add_parser("detect", help="在文本中检测英国地址")
    detect.add_argument("text", nargs="?", help="待检测文本；省略时从 --file 或标准输入读取")
    detect.add_argument("-f", "--file", type=Path, help="从文件读取文本")
    detect.add_argument("--min-confidence", type=float, default=0.0, help="置信度下限（0-1）")
    detect.add_argument("--allow-no-postcode", action="store_true", help="同时返回没有邮编的街道地址")
    detect.add_argument("--redact", action="store_true", help="输出脱敏后的文本")
    detect.add_argument("--json", action="store_true", help="以 JSON 输出")

    parse = commands.add_parser("parse", help="把一条地址拆成结构化字段")
    parse.add_argument("address", help="地址字符串")
    parse.add_argument("--json", action="store_true", help="以 JSON 输出")

    postcode = commands.add_parser("postcode", help="校验并拆解邮编")
    postcode.add_argument("value", help="邮编，例如 SW1A 2AA")
    postcode.add_argument("--json", action="store_true", help="以 JSON 输出")
    return parser


def main(argv: list[str] | None = None) -> int:
    """运行命令行，返回进程退出码。"""
    arguments = build_parser().parse_args(argv)
    if arguments.command == "detect":
        return _run_detect(arguments)
    if arguments.command == "parse":
        return _run_parse(arguments)
    return _run_postcode(arguments)


def _dump(payload: object) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def _print_fields(fields: dict[str, str | None], indent: str = "") -> None:
    for name, value in fields.items():
        if value:
            print(f"{indent}{_FIELD_LABELS[name]}: {value}")


def _read_text(arguments: argparse.Namespace) -> str:
    if arguments.text is not None:
        return arguments.text
    if arguments.file is not None:
        return arguments.file.read_text(encoding="utf-8")
    return sys.stdin.read()


def _run_detect(arguments: argparse.Namespace) -> int:
    text = _read_text(arguments)
    if arguments.redact:
        print(redact_addresses(text, min_confidence=arguments.min_confidence))
        return 0
    matches = detect_addresses(
        text,
        min_confidence=arguments.min_confidence,
        require_postcode=not arguments.allow_no_postcode,
    )
    if arguments.json:
        _dump([match.to_dict() for match in matches])
        return 0 if matches else 1
    if not matches:
        print("未检测到英国地址")
        return 1
    print(f"检测到 {len(matches)} 处英国地址：")
    for number, match in enumerate(matches, start=1):
        single_line = ", ".join(line.strip(" ,") for line in match.text.splitlines() if line.strip(" ,"))
        print(f"[{number}] {single_line}")
        print(f"    位置: {match.start}-{match.end}  置信度: {match.confidence:.2f}")
        _print_fields(match.address.to_dict(), indent="    ")
    return 0


def _run_parse(arguments: argparse.Namespace) -> int:
    address = parse_address(arguments.address)
    if arguments.json:
        _dump(address.to_dict())
    else:
        _print_fields(address.to_dict())
    return 0


def _run_postcode(arguments: argparse.Namespace) -> int:
    try:
        postcode = parse_postcode(arguments.value)
    except InvalidPostcodeError as error:
        if arguments.json:
            _dump({"valid": False, "error": str(error)})
        else:
            print(f"无效邮编: {error}")
        return 1
    if arguments.json:
        _dump({"valid": True, **postcode.to_dict()})
        return 0
    print(f"有效邮编: {postcode}")
    print(f"  外向码: {postcode.outward}  内向码: {postcode.inward}")
    print(f"  邮编区域: {postcode.area}（{postcode.area_name}）")
    note = "（跨境区域，仅供参考）" if postcode.is_cross_border else ""
    print(f"  所属地区: {postcode.nation}{note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
