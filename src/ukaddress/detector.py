"""在自由文本中检测英国地址。

核心思路：先定位合法邮编作为锚点，再向前回溯逗号/换行分隔的片段，
把看起来像地址行（门牌+街道、建筑名、城镇…）的部分并入，最后解析并打分。
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .data import (
    COUNTIES,
    COUNTRY_SPELLINGS,
    LEAD_IN_WORDS,
    MAJOR_TOWNS,
    SENTENCE_ABBREVIATIONS,
    STREET_ABBREVIATIONS,
    STRONG_STREET_TYPES,
)
from .parser import (
    FLOOR_PATTERN,
    NUMBER_PATTERN,
    PO_BOX_PATTERN,
    UNIT_PATTERN,
    Address,
    ends_with_street_type,
    has_building_keyword,
    parse_address,
    place_key,
)
from .postcode import Postcode, find_postcodes

MAX_LOOKBEHIND = 300
MAX_SEGMENTS = 7
MAX_PHRASE_WORDS = 6

_CAP_WORD = r"[A-Z][A-Za-z0-9'’&-]*\.?"
_DIGIT_WORD = r"\d+[A-Za-z]?"
_CONNECTOR = r"(?:of|the|upon|on|under|le|de|la|super|and|cum|next|&)"
_CAP_PHRASE = (
    rf"{_CAP_WORD}(?:[ \t]+(?:(?:{_CONNECTOR}|{_DIGIT_WORD})[ \t]+)*{_CAP_WORD})*"
)
_STREET_TYPE_WORDS = "|".join(
    sorted(STRONG_STREET_TYPES | set(STREET_ABBREVIATIONS), key=len, reverse=True)
)
_PREMISE_PREFIX = rf"(?:(?:{UNIT_PATTERN}|{FLOOR_PATTERN})[ \t]*,?[ \t]+)?"
_NUMBER_LED = rf"{_PREMISE_PREFIX}{NUMBER_PATTERN}[ \t]+{_CAP_PHRASE}"
_NUMBER_LED_LOOSE = (
    rf"{_PREMISE_PREFIX}{NUMBER_PATTERN}[ \t]+"
    rf"(?:[A-Za-z][A-Za-z'’-]*[ \t]+){{1,4}}?(?i:{_STREET_TYPE_WORDS})\b\.?"
)
_SUB_PREMISE = rf"(?:{UNIT_PATTERN}|{FLOOR_PATTERN}|{PO_BOX_PATTERN})"
_TAIL_GUARD = r"(?<![A-Za-z0-9.'’-])"

_SEGMENT = re.compile(r"[^,，\n]+")
_SUB_PREMISE_FULL = re.compile(_SUB_PREMISE)
_NUMBER_LED_FULL = re.compile(rf"(?:{_NUMBER_LED}|{_NUMBER_LED_LOOSE})")
_NUMBER_FULL = re.compile(NUMBER_PATTERN)
_CAP_PHRASE_FULL = re.compile(rf"{_CAP_PHRASE}(?:[ \t]+{_DIGIT_WORD})?")
_SUB_PREMISE_TAIL = re.compile(rf"{_TAIL_GUARD}{_SUB_PREMISE}$")
_NUMBER_LED_TAIL = re.compile(rf"{_TAIL_GUARD}(?:{_NUMBER_LED}|{_NUMBER_LED_LOOSE})$")
_CAP_PHRASE_TAIL = re.compile(rf"{_TAIL_GUARD}{_CAP_PHRASE}$")
_NUMBER_PREFIX = re.compile(rf"{_PREMISE_PREFIX}{NUMBER_PATTERN}[ \t]+")
_BREAK = re.compile(
    r"[.!?:;](?=\s|$)|[()\[\]{}\"“”<>|•。！？：；、（）「」《》]|(?<!\d)\s[-–—]\s|\s[-–—]\s(?!\d)"
)
_TRAILING_WORD = re.compile(r"([A-Za-z]+)$")
_COUNTRY_SUFFIX = re.compile(
    r"[ \t]*,?[ \t]*(?:\r?\n)?[ \t]*(?:"
    + "|".join(re.escape(name) for name in COUNTRY_SPELLINGS)
    + r")(?![A-Za-z])"
)
_STREET_ONLY = re.compile(
    rf"(?<![A-Za-z0-9.-]){_PREMISE_PREFIX}{NUMBER_PATTERN}[ \t]+"
    rf"(?:{_CAP_WORD}[ \t]+){{1,4}}?"
    r"(?:"
    + "|".join(
        sorted(
            {word.title() for word in STRONG_STREET_TYPES | set(STREET_ABBREVIATIONS)}
            | {word.upper() for word in STRONG_STREET_TYPES},
            key=len,
            reverse=True,
        )
    )
    + r")(?![A-Za-z])\.?"
)
_KNOWN_PLACE = re.compile(
    r"[ \t]*,?[ \t]*(?:\r?\n)?[ \t]*(?i:"
    + "|".join(re.escape(name) for name in sorted(MAJOR_TOWNS | COUNTIES, key=len, reverse=True))
    + r")(?![A-Za-z0-9-])"
)

_SIGNAL_WEIGHTS = {
    "postcode": 0.45,
    "postcode_canonical": 0.05,
    "numbered_street": 0.25,
    "premise": 0.15,
    "town": 0.15,
    "known_place": 0.05,
    "extra_detail": 0.05,
}


@dataclass(frozen=True)
class AddressMatch:
    """文本中检测到的一处地址。"""

    text: str
    start: int
    end: int
    address: Address
    confidence: float
    signals: tuple[str, ...]

    @property
    def postcode(self) -> Postcode | None:
        return self.address.postcode

    def to_dict(self) -> dict[str, object]:
        return {
            "text": self.text,
            "start": self.start,
            "end": self.end,
            "confidence": self.confidence,
            "signals": list(self.signals),
            "address": self.address.to_dict(),
        }


def detect_addresses(
    text: str, *, min_confidence: float = 0.0, require_postcode: bool = True
) -> list[AddressMatch]:
    """返回文本中所有英国地址，按出现位置排序。

    ``min_confidence`` 用于过滤低置信度结果（仅邮编约 0.5，完整地址 ≥ 0.85）。
    ``require_postcode=False`` 时额外返回没有邮编、但形如“门牌 + 街道”的片段。
    """
    if not isinstance(text, str):
        raise TypeError("text 必须是字符串")
    matches: list[AddressMatch] = []
    lower_bound = 0
    for found in find_postcodes(text):
        floor = max(lower_bound, found.start - MAX_LOOKBEHIND)
        start = _find_start(text, floor, found.start)
        end = _extend_country(text, found.end)
        matches.append(_build_match(text, start, end, canonical=found.is_canonical))
        lower_bound = end
    if not require_postcode:
        matches.extend(_find_street_only(text, [(match.start, match.end) for match in matches]))
        matches.sort(key=lambda match: match.start)
    return [match for match in matches if match.confidence >= min_confidence]


def contains_uk_address(text: str, *, min_confidence: float = 0.6) -> bool:
    """文本中是否存在达到置信度阈值的英国地址。"""
    return bool(detect_addresses(text, min_confidence=min_confidence))


def redact_addresses(
    text: str, *, replacement: str = "[UK_ADDRESS]", min_confidence: float = 0.5
) -> str:
    """把检测到的地址替换为占位符，用于脱敏。"""
    result = text
    for match in reversed(detect_addresses(text, min_confidence=min_confidence)):
        result = f"{result[:match.start]}{replacement}{result[match.end:]}"
    return result


def _build_match(text: str, start: int, end: int, *, canonical: bool) -> AddressMatch:
    snippet = text[start:end]
    address = parse_address(snippet)
    confidence, signals = _score(address, canonical=canonical)
    return AddressMatch(snippet, start, end, address, confidence, signals)


def _score(address: Address, *, canonical: bool) -> tuple[float, tuple[str, ...]]:
    signals: list[str] = []
    if address.postcode:
        signals.append("postcode")
        if canonical:
            signals.append("postcode_canonical")
    if address.building_number and address.street:
        signals.append("numbered_street")
    elif address.has_premise:
        signals.append("premise")
    if address.town:
        signals.append("town")
    if address.county or (address.town and place_key(address.town) in MAJOR_TOWNS):
        signals.append("known_place")
    if address.country or address.sub_building:
        signals.append("extra_detail")
    total = sum(_SIGNAL_WEIGHTS[signal] for signal in signals)
    return round(min(total, 1.0), 2), tuple(signals)


def _extend_country(text: str, position: int) -> int:
    suffix = _COUNTRY_SUFFIX.match(text, position)
    return suffix.end() if suffix else position


def _content_offset_after_break(segment: str) -> int:
    """返回片段中最后一个句子边界之后的位置；没有边界时为 0。"""
    cut = 0
    for boundary in _BREAK.finditer(segment):
        if boundary.group() == ".":
            word = _TRAILING_WORD.search(segment[: boundary.start()])
            if word and (len(word.group(1)) == 1 or word.group(1).casefold() in SENTENCE_ABBREVIATIONS):
                continue
        cut = boundary.end()
    return cut


def _is_known_place(value: str) -> bool:
    key = place_key(value)
    return key in MAJOR_TOWNS or key in COUNTIES


def _is_number_before_place(value: str) -> bool:
    """识别 ``2019 London`` 这种“数字 + 地名”，它不是门牌加街道。"""
    return _is_known_place(_NUMBER_PREFIX.sub("", value, count=1))


def _phrase_kind(phrase: str) -> str:
    if ends_with_street_type(phrase):
        return "street"
    if has_building_keyword(phrase) or phrase.startswith("The "):
        return "building"
    return "name"


def _classify(candidate: str) -> str | None:
    """判断整个片段是否是一行地址，并返回其类型。"""
    if _SUB_PREMISE_FULL.fullmatch(candidate):
        return "unit"
    if _NUMBER_LED_FULL.fullmatch(candidate):
        return None if _is_number_before_place(candidate) else "numbered"
    if _NUMBER_FULL.fullmatch(candidate):
        return "number"
    if _is_known_place(candidate):
        return "name"
    words = candidate.split()
    if words[0].casefold() in LEAD_IN_WORDS or len(words) > MAX_PHRASE_WORDS:
        return None
    if _CAP_PHRASE_FULL.fullmatch(candidate):
        return _phrase_kind(candidate)
    return None


def _is_allowed(kind: str, *, numbered_seen: bool, street_seen: bool, previous: str | None) -> bool:
    if kind in ("unit", "building"):
        return True
    if kind in ("numbered", "street"):
        return not numbered_seen
    if kind == "number":
        return not numbered_seen and previous in ("street", "name", "building")
    return not street_seen


def _extract_tail(candidate: str, *, numbered_seen: bool, street_seen: bool) -> tuple[int, str] | None:
    """从一段普通句子的末尾截取地址开头，例如 ``send it to 10 Downing Street``。"""
    unit = _SUB_PREMISE_TAIL.search(candidate)
    if unit:
        return unit.start(), "unit"
    if not numbered_seen:
        numbered = _NUMBER_LED_TAIL.search(candidate)
        if numbered and not _is_number_before_place(numbered.group()):
            return numbered.start(), "numbered"
    phrase = _CAP_PHRASE_TAIL.search(candidate)
    if phrase is None:
        return None
    offset = phrase.start()
    words = phrase.group().split()
    trimmed = False
    while words and (words[0].casefold() in LEAD_IN_WORDS or (trimmed and not words[0][0].isupper())):
        offset = candidate.index(words[0], offset) + len(words[0])
        offset += len(candidate[offset:]) - len(candidate[offset:].lstrip())
        words.pop(0)
        trimmed = True
    if not words:
        return None
    kind = _phrase_kind(candidate[offset:])
    if trimmed and kind == "name" and not _is_known_place(candidate[offset:]):
        return None
    if not _is_allowed(kind, numbered_seen=numbered_seen, street_seen=street_seen, previous=None):
        return None
    return offset, kind


def _find_start(text: str, lower_bound: int, anchor: int) -> int:
    """从邮编位置向前回溯，找到地址的起点。"""
    start = anchor
    cursor = anchor
    numbered_seen = False
    street_seen = False
    previous: str | None = None
    accepted = 0
    segments = [
        (lower_bound + segment.start(), lower_bound + segment.end())
        for segment in _SEGMENT.finditer(text[lower_bound:anchor])
    ]
    for segment_start, segment_end in reversed(segments):
        raw = text[segment_start:segment_end]
        stripped = raw.strip()
        if not stripped:
            continue
        content_start = segment_start + len(raw) - len(raw.lstrip())
        content_end = content_start + len(stripped)
        if text[content_end:cursor].count("\n") >= 2:
            break
        cut = _content_offset_after_break(stripped)
        candidate = stripped[cut:].lstrip()
        candidate_start = content_start + len(stripped) - len(candidate)
        if not candidate:
            break
        kind = _classify(candidate)
        if kind is None or not _is_allowed(
            kind, numbered_seen=numbered_seen, street_seen=street_seen, previous=previous
        ):
            tail = _extract_tail(candidate, numbered_seen=numbered_seen, street_seen=street_seen)
            if tail is not None:
                start = candidate_start + tail[0]
            break
        start = candidate_start
        cursor = start
        accepted += 1
        previous = kind
        if kind in ("numbered", "number"):
            numbered_seen = True
            street_seen = True
        elif kind == "street":
            street_seen = True
        if cut or accepted >= MAX_SEGMENTS:
            break
    return start


def _find_street_only(text: str, occupied: list[tuple[int, int]]) -> list[AddressMatch]:
    """查找没有邮编的“门牌 + 街道（+ 已知城镇）”片段。"""
    results: list[AddressMatch] = []
    for street in _STREET_ONLY.finditer(text):
        start, end = street.span()
        if any(start < taken_end and end > taken_start for taken_start, taken_end in occupied):
            continue
        for _ in range(2):
            place = _KNOWN_PLACE.match(text, end)
            if place is None:
                break
            end = place.end()
        end = _extend_country(text, end)
        if any(start < taken_end and end > taken_start for taken_start, taken_end in occupied):
            continue
        results.append(_build_match(text, start, end, canonical=False))
    return results
