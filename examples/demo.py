"""演示脚本：python examples/demo.py"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ukaddress import detect_addresses, parse_address, parse_postcode, redact_addresses


def main() -> None:
    text = (Path(__file__).parent / "sample.txt").read_text(encoding="utf-8")

    print("== 1. 文本中的地址 ==")
    for match in detect_addresses(text):
        fields = {name: value for name, value in match.address.to_dict().items() if value}
        print(f"[{match.confidence:.2f}] {' | '.join(match.address.lines())}")
        print(f"       位置 {match.start}-{match.end}  字段 {fields}")

    print("\n== 2. 只保留高置信度（>= 0.8）的完整地址 ==")
    for match in detect_addresses(text, min_confidence=0.8):
        print(" -", ", ".join(match.address.lines()))

    print("\n== 3. 邮编校验 ==")
    postcode = parse_postcode("sw1a2aa")
    print(postcode, postcode.area_name, postcode.nation)

    print("\n== 4. 单条地址解析 ==")
    print(parse_address("Flat 3, 12 Hill Street, Mayfair, London W1J 5LS, UK").to_dict())

    print("\n== 5. 脱敏 ==")
    print(redact_addresses("Send it to 10 Downing Street, London SW1A 2AA today."))


if __name__ == "__main__":
    main()
