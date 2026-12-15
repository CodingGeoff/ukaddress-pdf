"""英国邮编（postcode）的校验、规范化与文本提取。"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .data import (
    COUNTRY_SPELLINGS,
    CROSS_BORDER_AREAS,
    CROWN_DEPENDENCY_AREAS,
    LONDON_AREAS,
    NORTHERN_IRELAND_AREAS,
    POSTCODE_AREAS,
    SCOTLAND_AREAS,
    WALES_AREAS,
)

_SHAPE = re.compile(r"\s*([A-Z]{1,2})([0-9][0-9A-Z]?)\s*([0-9])([A-Z]{2})\s*")
_GIROBANK = re.compile(r"\s*GIR\s*0AA\s*")
_CANDIDATE = re.compile(
    r"(?<![A-Za-z0-9])"
    r"(?:[A-Za-z]{1,2}[0-9][0-9A-Za-z]?[ \t]{0,2}[0-9][A-Za-z]{2}"
    r"|[Gg][Ii][Rr][ \t]{0,2}0[Aa]{2})"
    r"(?![A-Za-z0-9])"
)
_ORDINAL_INWARD = re.compile(r"(?:1ST|2ND|3RD|[04-9]TH)$", re.IGNORECASE)
_FOLLOWING_WORD = re.compile(
    r"[ \t]+(?!(?:" + "|".join(re.escape(name) for name in COUNTRY_SPELLINGS) + r")(?![A-Za-z]))[A-Za-z]"
)

_THIRD_POSITION_LETTERS = frozenset("ABCDEFGHJKPSTUW")
_FOURTH_POSITION_LETTERS = frozenset("ABEHMNPRVWXY")
_INWARD_FORBIDDEN_LETTERS = frozenset("CIKMOV")


class InvalidPostcodeError(ValueError):
    """输入不是合法的英国邮编。"""


@dataclass(frozen=True)
class Postcode:
    """已通过校验的英国邮编，例如 ``SW1A 2AA``。"""

    area: str
    district: str
    sector: str
    unit: str

    @property
    def outward(self) -> str:
        return f"{self.area}{self.district}"

    @property
    def inward(self) -> str:
        return f"{self.sector}{self.unit}"

    @property
    def compact(self) -> str:
        return f"{self.outward}{self.inward}"

    @property
    def area_name(self) -> str:
        if self.area == "GIR":
            return "Girobank"
        return POSTCODE_AREAS[self.area]

    @property
    def nation(self) -> str:
        """邮编区域所属的主要地区；跨境区域仅为近似值。"""
        if self.area in CROWN_DEPENDENCY_AREAS:
            return CROWN_DEPENDENCY_AREAS[self.area]
        if self.area in NORTHERN_IRELAND_AREAS:
            return "Northern Ireland"
        if self.area in SCOTLAND_AREAS:
            return "Scotland"
        if self.area in WALES_AREAS:
            return "Wales"
        return "England"

    @property
    def is_cross_border(self) -> bool:
        return self.area in CROSS_BORDER_AREAS

    @property
    def is_london(self) -> bool:
        return self.area in LONDON_AREAS

    @property
    def is_crown_dependency(self) -> bool:
        return self.area in CROWN_DEPENDENCY_AREAS

    def to_dict(self) -> dict[str, object]:
        return {
            "postcode": str(self),
            "area": self.area,
            "district": self.district,
            "sector": self.sector,
            "unit": self.unit,
            "outward": self.outward,
            "inward": self.inward,
            "area_name": self.area_name,
            "nation": self.nation,
            "is_cross_border": self.is_cross_border,
        }

    def __str__(self) -> str:
        return f"{self.outward} {self.inward}"


@dataclass(frozen=True)
class PostcodeMatch:
    """在文本中找到的邮编及其位置。"""

    postcode: Postcode
    start: int
    end: int
    raw: str

    @property
    def is_canonical(self) -> bool:
        return self.raw == str(self.postcode)


def parse_postcode(value: str) -> Postcode:
    """校验并拆解邮编，非法时抛出 :class:`InvalidPostcodeError`。"""
    if not isinstance(value, str):
        raise InvalidPostcodeError("邮编必须是字符串")
    candidate = value.upper()
    if _GIROBANK.fullmatch(candidate):
        return Postcode("GIR", "", "0", "AA")
    shape = _SHAPE.fullmatch(candidate)
    if shape is None:
        raise InvalidPostcodeError(f"{value!r} 不符合英国邮编的基本结构")
    area, district, sector, unit = shape.groups()
    if area not in POSTCODE_AREAS:
        raise InvalidPostcodeError(f"{area!r} 不是有效的邮编区域")
    suffix = district[-1]
    if suffix.isalpha():
        if area not in LONDON_AREAS:
            raise InvalidPostcodeError(f"区域 {area} 不存在带字母后缀的分区 {area}{district}")
        allowed = _THIRD_POSITION_LETTERS if len(area) == 1 else _FOURTH_POSITION_LETTERS
        if suffix not in allowed:
            raise InvalidPostcodeError(f"分区 {area}{district} 的字母后缀 {suffix!r} 不合法")
    if _INWARD_FORBIDDEN_LETTERS.intersection(unit):
        raise InvalidPostcodeError(f"内向码 {sector}{unit} 含有不允许的字母（C I K M O V）")
    return Postcode(area, district, sector, unit)


def is_valid_postcode(value: str) -> bool:
    """判断字符串是否为合法英国邮编。"""
    try:
        parse_postcode(value)
    except InvalidPostcodeError:
        return False
    return True


def normalise_postcode(value: str) -> str:
    """返回标准写法（大写，中间一个空格），例如 ``sw1a2aa`` → ``SW1A 2AA``。"""
    return str(parse_postcode(value))


def find_postcodes(text: str, *, allow_mixed_case: bool = False) -> list[PostcodeMatch]:
    """在自由文本中查找所有合法邮编。

    默认要求邮编字母全大写或全小写，以避免把 ``E1 2nd`` 这类普通文本误判为邮编；
    形如序数词的内向码（``2ND``、``4TH``）后面紧跟普通单词时同样跳过，例如 ``E1 2ND FLOOR``。
    """
    if not isinstance(text, str):
        raise TypeError("text 必须是字符串")
    found: list[PostcodeMatch] = []
    for candidate in _CANDIDATE.finditer(text):
        raw = candidate.group()
        letters = [char for char in raw if char.isalpha()]
        uniform = all(char.isupper() for char in letters) or all(char.islower() for char in letters)
        if not uniform and not allow_mixed_case:
            continue
        if _ORDINAL_INWARD.search(raw) and _FOLLOWING_WORD.match(text, candidate.end()):
            continue
        try:
            postcode = parse_postcode(raw)
        except InvalidPostcodeError:
            continue
        found.append(PostcodeMatch(postcode, candidate.start(), candidate.end(), raw))
    return found
