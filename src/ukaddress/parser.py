"""把一条英国地址字符串拆解为结构化字段。"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .data import (
    BUILDING_KEYWORDS,
    COUNTIES,
    COUNTRIES,
    MAJOR_TOWNS,
    PLACE_CONNECTORS,
    PLACE_PREFIX_WORDS,
    STREET_ABBREVIATIONS,
    STRONG_STREET_TYPES,
    WEAK_STREET_TYPES,
)
from .postcode import Postcode, find_postcodes

NUMBER_PATTERN = r"\d+[A-Za-z]?(?:[ \t]?[-–/][ \t]?\d+[A-Za-z]?)?(?![A-Za-z0-9])"
UNIT_PATTERN = (
    r"(?i:flat|apartment|apt\.?|unit|suite|room|studio|block)[ \t]+"
    r"(?:\d+[A-Za-z]?|[A-Z]\d*)(?:[-/]\d+[A-Za-z]?)?(?![A-Za-z0-9])"
)
FLOOR_PATTERN = (
    r"(?i:\d+(?:st|nd|rd|th)|lower[ \t]+ground|ground|first|second|third|fourth|fifth|top|basement)"
    r"[ \t]+(?i:floor|flat)(?:[ \t]+(?i:flat))?(?![A-Za-z0-9])"
)
PO_BOX_PATTERN = r"(?i:p\.?[ \t]?o\.?[ \t]?box)[ \t]+\d+(?![A-Za-z0-9])"

_SEPARATORS = re.compile(r"[,;\n]+")
_WHITESPACE = re.compile(r"\s+")
_LEADING_NUMBER = re.compile(rf"({NUMBER_PATTERN})\s+(\S.*)")
_NUMBER_ONLY = re.compile(NUMBER_PATTERN)
_SUB_BUILDING = re.compile(rf"(?:{UNIT_PATTERN}|{FLOOR_PATTERN})")
_PO_BOX = re.compile(PO_BOX_PATTERN)
_NUMBER_LABEL = re.compile(r"(?i:no\.?|number)[ \t]*(?=\d)")


@dataclass(frozen=True)
class Address:
    """解析后的英国地址。"""

    raw: str
    sub_building: str | None = None
    po_box: str | None = None
    building_name: str | None = None
    building_number: str | None = None
    street: str | None = None
    locality: str | None = None
    town: str | None = None
    county: str | None = None
    postcode: Postcode | None = None
    country: str | None = None

    @property
    def has_premise(self) -> bool:
        """是否包含能定位到具体门牌或建筑的信息。"""
        return bool(self.street or self.building_name or self.po_box)

    @property
    def is_complete(self) -> bool:
        """是否同时具备门牌/建筑、城镇和邮编。"""
        return bool(self.has_premise and self.town and self.postcode)

    def lines(self) -> list[str]:
        """按英国信封习惯输出的地址行。"""
        street_line = " ".join(part for part in (self.building_number, self.street) if part)
        candidates = (
            self.sub_building,
            self.po_box,
            self.building_name,
            street_line,
            self.locality,
            self.town,
            self.county,
            str(self.postcode) if self.postcode else None,
            self.country,
        )
        return [line for line in candidates if line]

    def to_dict(self) -> dict[str, str | None]:
        return {
            "sub_building": self.sub_building,
            "po_box": self.po_box,
            "building_name": self.building_name,
            "building_number": self.building_number,
            "street": self.street,
            "locality": self.locality,
            "town": self.town,
            "county": self.county,
            "postcode": str(self.postcode) if self.postcode else None,
            "country": self.country,
        }


def place_key(value: str) -> str:
    """生成用于匹配城镇、郡、国家名称的规范化键。"""
    key = _WHITESPACE.sub(" ", value.replace(".", "")).strip().casefold()
    key = key.replace(" & ", " and ")
    if key.startswith("co "):
        key = "county " + key[3:]
    return key


def street_type_index(tokens: list[str], *, numbered: bool) -> int | None:
    """返回最后一个街道类型词（Street、Road…）的位置。

    ``numbered`` 表示片段以门牌号开头；只有这种情况下才接受弱类型词（Hill、Park…）
    以及出现在中间的 ``St`` 缩写，避免把 ``Notting Hill``、``Lytham St Annes`` 当成街道。
    """
    strong: int | None = None
    weak: int | None = None
    final = len(tokens) - 1
    for index, token in enumerate(tokens):
        if index == 0:
            continue
        word = token.rstrip(".").casefold()
        if word == "st":
            previous = tokens[index - 1]
            if _is_street_word(previous.rstrip(".").casefold()) or _NUMBER_ONLY.fullmatch(previous):
                continue
            if index != final and (strong is not None or not numbered):
                continue
        if word in STRONG_STREET_TYPES or word in STREET_ABBREVIATIONS:
            strong = index
        elif word in WEAK_STREET_TYPES and index >= 2:
            weak = index
    if strong is not None:
        return strong
    return weak if numbered else None


def ends_with_street_type(value: str) -> bool:
    """判断片段是否以强街道类型词结尾，例如 ``Church Lane``。"""
    tokens = value.split()
    if len(tokens) < 2:
        return False
    return street_type_index(tokens, numbered=False) == len(tokens) - 1


def has_building_keyword(value: str) -> bool:
    """判断片段是否像建筑或机构名称，例如 ``Rose Cottage``。"""
    return any(token.strip(".,'’").casefold() in BUILDING_KEYWORDS for token in value.split())


def parse_address(raw: str) -> Address:
    """把地址字符串解析为 :class:`Address`。

    支持逗号分隔的单行写法和多行写法；邮编、国家、郡均为可选。
    """
    if not isinstance(raw, str):
        raise TypeError("地址必须是字符串")
    working = raw
    postcode: Postcode | None = None
    found = find_postcodes(raw, allow_mixed_case=True)
    if found:
        last = found[-1]
        postcode = last.postcode
        working = f"{raw[:last.start]},{raw[last.end:]}"

    parts = [_clean_part(part) for part in _SEPARATORS.split(working)]
    parts = [part for part in parts if part]

    country: str | None = None
    county: str | None = None
    if parts and place_key(parts[-1]) in COUNTRIES:
        country = COUNTRIES[place_key(parts.pop())]
    if parts and place_key(parts[-1]) in COUNTIES:
        county = parts.pop()
    if parts:
        pieces, tail_county, tail_country = _split_final_part(
            parts.pop(), want_county=county is None, want_country=country is None
        )
        parts.extend(pieces)
        county = county or tail_county
        country = country or tail_country

    sub_buildings: list[str] = []
    po_box: str | None = None
    remaining: list[str] = []
    for part in parts:
        rest = part
        while True:
            unit = _SUB_BUILDING.match(rest)
            if unit is None:
                break
            sub_buildings.append(unit.group())
            rest = rest[unit.end():].lstrip(" ,")
        box = _PO_BOX.match(rest)
        if box is not None and po_box is None:
            po_box = box.group()
            rest = rest[box.end():].lstrip(" ,")
        if rest:
            remaining.append(rest)

    remaining = _merge_detached_numbers(remaining)
    street_position = _find_street_position(remaining)

    building_number: str | None = None
    street: str | None = None
    building_names: list[str] = []
    localities: list[str] = []
    town: str | None = None

    if street_position is None:
        if remaining:
            last_part = remaining[-1]
            leading = remaining[:-1]
            if has_building_keyword(last_part) and place_key(last_part) not in MAJOR_TOWNS:
                leading = remaining
            else:
                town = last_part
            for part in leading:
                (building_names if has_building_keyword(part) else localities).append(part)
    else:
        building_names = remaining[:street_position]
        street_part = remaining[street_position]
        following = remaining[street_position + 1:]
        numbered = _LEADING_NUMBER.fullmatch(street_part)
        if numbered:
            building_number = re.sub(r"\s*([-–/])\s*", r"\1", numbered.group(1))
            street = numbered.group(2)
        else:
            street = street_part
        if numbered and following and ends_with_street_type(following[0]):
            street = f"{street}, {following.pop(0)}"
        if following:
            town = following.pop()
            localities = following

    return Address(
        raw=raw,
        sub_building=", ".join(sub_buildings) or None,
        po_box=po_box,
        building_name=", ".join(building_names) or None,
        building_number=building_number,
        street=street,
        locality=", ".join(localities) or None,
        town=town,
        county=county,
        postcode=postcode,
        country=country,
    )


def _clean_part(part: str) -> str:
    cleaned = _NUMBER_LABEL.sub("", _WHITESPACE.sub(" ", part).strip(), count=1)
    stripped = cleaned.rstrip(". ")
    if not stripped:
        return ""
    last_word = stripped.split()[-1].casefold()
    if cleaned.endswith(".") and last_word in STREET_ABBREVIATIONS:
        return stripped + "."
    return stripped


def _is_street_word(word: str) -> bool:
    return word in STRONG_STREET_TYPES or word in STREET_ABBREVIATIONS or word in WEAK_STREET_TYPES


def _pop_known_tail(tokens: list[str], lookup, max_words: int) -> tuple[list[str], str | None]:
    for size in range(min(max_words, len(tokens) - 1), 0, -1):
        candidate = " ".join(tokens[-size:])
        if place_key(candidate) in lookup:
            return tokens[:-size], candidate
    return tokens, None


def _split_final_part(
    part: str, *, want_county: bool, want_country: bool
) -> tuple[list[str], str | None, str | None]:
    """拆开没有逗号分隔的末段，例如 ``10 Downing Street London``。"""
    tokens = part.split()
    county: str | None = None
    country: str | None = None
    if want_country:
        tokens, found_country = _pop_known_tail(tokens, COUNTRIES, 2)
        if found_country:
            country = COUNTRIES[place_key(found_country)]
    if place_key(" ".join(tokens)) in COUNTIES or place_key(" ".join(tokens)) in MAJOR_TOWNS:
        return [" ".join(tokens)], county, country
    if want_county:
        tokens, county = _pop_known_tail(tokens, COUNTIES, 4)
    if place_key(" ".join(tokens)) in MAJOR_TOWNS:
        return [" ".join(tokens)], county, country

    town: str | None = None
    head, candidate_town = _pop_known_tail(tokens, MAJOR_TOWNS, 3)
    if candidate_town:
        last_word = head[-1].casefold()
        blocked = last_word in PLACE_CONNECTORS or (len(head) == 1 and last_word in PLACE_PREFIX_WORDS)
        if not blocked:
            tokens, town = head, candidate_town

    pieces: list[str] = []
    starts_with_number = _NUMBER_ONLY.match(tokens[0]) is not None
    split_at = street_type_index(tokens, numbered=starts_with_number)
    if split_at is not None and split_at < len(tokens) - 1:
        pieces.append(" ".join(tokens[: split_at + 1]))
        pieces.append(" ".join(tokens[split_at + 1:]))
    else:
        pieces.append(" ".join(tokens))
    if town:
        pieces.append(town)
    return pieces, county, country


def _merge_detached_numbers(parts: list[str]) -> list[str]:
    """把 ``10, Downing Street`` 这种门牌号独立成段的写法合并回去。"""
    merged: list[str] = []
    index = 0
    while index < len(parts):
        part = parts[index]
        if _NUMBER_ONLY.fullmatch(part) and index + 1 < len(parts):
            merged.append(f"{part} {parts[index + 1]}")
            index += 2
        else:
            merged.append(part)
            index += 1
    return merged


def _find_street_position(parts: list[str]) -> int | None:
    for index, part in enumerate(parts):
        if _LEADING_NUMBER.fullmatch(part):
            return index
    for index, part in enumerate(parts):
        if ends_with_street_type(part):
            return index
    return None
