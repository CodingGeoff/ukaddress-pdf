import pytest

from ukaddress import (
    InvalidPostcodeError,
    Postcode,
    find_postcodes,
    is_valid_postcode,
    normalise_postcode,
    parse_postcode,
)
from ukaddress.data import POSTCODE_AREAS


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("M1 1AE", "M1 1AE"),
        ("B33 8TH", "B33 8TH"),
        ("CR2 6XH", "CR2 6XH"),
        ("DN55 1PT", "DN55 1PT"),
        ("W1A 1HQ", "W1A 1HQ"),
        ("EC1A 1BB", "EC1A 1BB"),
        ("sw1a2aa", "SW1A 2AA"),
        ("  Sw1A   2aA ", "SW1A 2AA"),
        ("m11ae", "M1 1AE"),
        ("GIR 0AA", "GIR 0AA"),
        ("gir0aa", "GIR 0AA"),
    ],
)
def test_valid_postcodes_are_normalised(raw, expected):
    assert is_valid_postcode(raw)
    assert normalise_postcode(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "SW1A",
        "2AA",
        "12345",
        "QQ1 1AA",
        "ZZ1 1AA",
        "A1 1AA",
        "SW1A 2AC",
        "M1 1AI",
        "M1 1KA",
        "M1A 1AA",
        "LS1A 1AA",
        "SW1Q 1AA",
        "W1I 1AA",
        "SW1A 22A",
        "SW1A-2AA",
        "S W1A 2AA",
        "SW1A 2AAA",
        "SW1A 2AA London",
        None,
        12345,
    ],
)
def test_invalid_postcodes_are_rejected(raw):
    assert not is_valid_postcode(raw)
    with pytest.raises(InvalidPostcodeError):
        parse_postcode(raw)


def test_invalid_postcode_error_is_a_value_error():
    assert issubclass(InvalidPostcodeError, ValueError)


def test_postcode_components():
    postcode = parse_postcode("sw1a 2aa")
    assert postcode == Postcode(area="SW", district="1A", sector="2", unit="AA")
    assert postcode.outward == "SW1A"
    assert postcode.inward == "2AA"
    assert postcode.compact == "SW1A2AA"
    assert str(postcode) == "SW1A 2AA"
    assert postcode.area_name == "London SW"
    assert postcode.is_london


def test_single_letter_area_with_two_digit_district():
    postcode = parse_postcode("B338TH")
    assert (postcode.area, postcode.district, postcode.inward) == ("B", "33", "8TH")


def test_postcode_is_hashable_and_immutable():
    postcode = parse_postcode("M1 1AE")
    assert {postcode, parse_postcode("m11ae")} == {postcode}
    with pytest.raises(AttributeError):
        postcode.area = "L"


def test_postcode_to_dict():
    assert parse_postcode("EH1 2NG").to_dict() == {
        "postcode": "EH1 2NG",
        "area": "EH",
        "district": "1",
        "sector": "2",
        "unit": "NG",
        "outward": "EH1",
        "inward": "2NG",
        "area_name": "Edinburgh",
        "nation": "Scotland",
        "is_cross_border": False,
    }


@pytest.mark.parametrize(
    ("raw", "nation"),
    [
        ("SW1A 2AA", "England"),
        ("M1 1AE", "England"),
        ("EH1 2NG", "Scotland"),
        ("G1 1AA", "Scotland"),
        ("CF10 3RB", "Wales"),
        ("BT1 5GS", "Northern Ireland"),
        ("JE2 3AB", "Jersey"),
        ("GY1 1AA", "Guernsey"),
        ("IM1 1AA", "Isle of Man"),
        ("GIR 0AA", "England"),
    ],
)
def test_nation(raw, nation):
    assert parse_postcode(raw).nation == nation


def test_cross_border_and_crown_dependency_flags():
    assert parse_postcode("CH5 1AA").is_cross_border
    assert not parse_postcode("SW1A 2AA").is_cross_border
    assert parse_postcode("JE2 3AB").is_crown_dependency
    assert not parse_postcode("BT1 5GS").is_crown_dependency


def test_all_124_postcode_areas_are_accepted():
    assert len(POSTCODE_AREAS) == 124
    for area, name in POSTCODE_AREAS.items():
        postcode = parse_postcode(f"{area}1 1AA")
        assert postcode.area == area
        assert postcode.area_name == name


def test_find_postcodes_reports_positions():
    text = "From SW1A 2AA to m1 1ae, then EC1A1BB."
    found = find_postcodes(text)
    assert [str(item.postcode) for item in found] == ["SW1A 2AA", "M1 1AE", "EC1A 1BB"]
    for item in found:
        assert text[item.start:item.end] == item.raw
    assert [item.is_canonical for item in found] == [True, False, False]


def test_find_postcodes_handles_punctuation_boundaries():
    found = find_postcodes("(SW1A 2AA), #M1 1AE; LS1 4AP.")
    assert [str(item.postcode) for item in found] == ["SW1A 2AA", "M1 1AE", "LS1 4AP"]


@pytest.mark.parametrize(
    "text",
    [
        "Order ref AB12 3CD4 shipped",
        "Token XSW1A 2AA",
        "Serial SW1A 2AAX",
        "Split SW1A\n2AA across lines",
        "Too far SW1A    2AA apart",
        "Unknown area QQ1 1AA",
        "Nothing to see here",
        "",
    ],
)
def test_find_postcodes_ignores_lookalikes(text):
    assert find_postcodes(text) == []


def test_find_postcodes_rejects_mixed_case_by_default():
    assert find_postcodes("Room E1 2nd floor") == []
    assert find_postcodes("Sw1a 2Aa") == []
    relaxed = find_postcodes("Sw1a 2Aa", allow_mixed_case=True)
    assert [str(item.postcode) for item in relaxed] == ["SW1A 2AA"]


def test_find_postcodes_skips_ordinals_followed_by_words():
    assert find_postcodes("ROOM E1 2ND FLOOR") == []
    assert find_postcodes("gate w1 4th door") == []


@pytest.mark.parametrize("text", ["Leeds LS1 4TH", "Leeds LS1 4TH, UK", "Leeds LS1 4TH UK", "LS1 4TH\nThanks"])
def test_find_postcodes_keeps_ordinal_like_postcodes_at_end_of_address(text):
    assert [str(item.postcode) for item in find_postcodes(text)] == ["LS1 4TH"]


def test_find_postcodes_requires_a_string():
    with pytest.raises(TypeError):
        find_postcodes(None)
