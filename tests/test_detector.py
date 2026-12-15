import json

import pytest

from ukaddress import contains_uk_address, detect_addresses, redact_addresses


def detect_one(text, **options):
    matches = detect_addresses(text, **options)
    assert len(matches) == 1, [match.text for match in matches]
    return matches[0]


def fields(match):
    return {name: value for name, value in match.address.to_dict().items() if value}


@pytest.mark.parametrize(
    ("text", "expected_text"),
    [
        (
            "Please send the parcel to 10 Downing Street, London SW1A 2AA by Friday.",
            "10 Downing Street, London SW1A 2AA",
        ),
        (
            "Call 020 7946 0000 or write to 221B Baker Street, London NW1 6XE.",
            "221B Baker Street, London NW1 6XE",
        ),
        ("Visit Buckingham Palace, London SW1A 1AA, UK.", "Buckingham Palace, London SW1A 1AA, UK"),
        (
            "Our office is at Rose Cottage, 12 Mill Lane, Ambleside, Cumbria LA22 9DH.",
            "Rose Cottage, 12 Mill Lane, Ambleside, Cumbria LA22 9DH",
        ),
        ("Hello John, 10 Downing Street, London SW1A 2AA", "10 Downing Street, London SW1A 2AA"),
        ("Send to 10 Downing Street London SW1A 2AA", "10 Downing Street London SW1A 2AA"),
        (
            "Address: Unit 5, Riverside Business Park, Mill Road, Leeds LS1 4AP",
            "Unit 5, Riverside Business Park, Mill Road, Leeds LS1 4AP",
        ),
        (
            "Visit us at The Old Rectory, Church Lane, Little Snoring, Fakenham NR21 0HZ today",
            "The Old Rectory, Church Lane, Little Snoring, Fakenham NR21 0HZ",
        ),
        ("HQ: 12-14 High St., St Albans, Herts AL1 3AA", "12-14 High St., St Albans, Herts AL1 3AA"),
        ("Write to PO Box 123, Leeds LS1 1AA.", "PO Box 123, Leeds LS1 1AA"),
        (
            "Total 2 items; ship to 2nd Floor, Acme House, 5 Station Road, Reading RG1 1AA",
            "2nd Floor, Acme House, 5 Station Road, Reading RG1 1AA",
        ),
        ('"10 Downing Street, London SW1A 2AA" is famous', "10 Downing Street, London SW1A 2AA"),
        (
            "Head Office - 1 Canada Square, Canary Wharf, London E14 5AB",
            "1 Canada Square, Canary Wharf, London E14 5AB",
        ),
        ("see you at 5 Herne Hill London SE24 9NE", "5 Herne Hill London SE24 9NE"),
        (
            "Deliver to Cardiff Castle, Castle Street, Cardiff CF10 3RB, Wales",
            "Cardiff Castle, Castle Street, Cardiff CF10 3RB, Wales",
        ),
        ("i live at 10 downing street, london sw1a 2aa", "10 downing street, london sw1a 2aa"),
        ("I live in flat 2, 10 Downing Street, London SW1A 2AA", "flat 2, 10 Downing Street, London SW1A 2AA"),
        ("Lives in St Andrews KY16 9AJ", "St Andrews KY16 9AJ"),
        ("My postcode is SW1A 2AA", "SW1A 2AA"),
        ("Postcode: SW1A 2AA", "SW1A 2AA"),
    ],
)
def test_detects_address_inside_sentence(text, expected_text):
    match = detect_one(text)
    assert match.text == expected_text
    assert text[match.start:match.end] == expected_text


def test_detected_address_is_parsed():
    match = detect_one("Please send the parcel to 10 Downing Street, London SW1A 2AA by Friday.")
    assert fields(match) == {
        "building_number": "10",
        "street": "Downing Street",
        "town": "London",
        "postcode": "SW1A 2AA",
    }
    assert str(match.postcode) == "SW1A 2AA"
    assert match.address.is_complete


def test_detects_multiline_address_block():
    text = "Ship to:\nFlat 2\n221B Baker Street\nLondon\nNW1 6XE\nUnited Kingdom\n\nThanks"
    match = detect_one(text)
    assert match.text == "Flat 2\n221B Baker Street\nLondon\nNW1 6XE\nUnited Kingdom"
    assert fields(match) == {
        "sub_building": "Flat 2",
        "building_number": "221B",
        "street": "Baker Street",
        "town": "London",
        "postcode": "NW1 6XE",
        "country": "United Kingdom",
    }
    assert match.confidence == 1.0


def test_blank_line_stops_backtracking():
    match = detect_one("John Smith\n\n10 Downing Street\nLondon\nSW1A 2AA")
    assert match.text == "10 Downing Street\nLondon\nSW1A 2AA"


def test_recipient_name_is_not_part_of_address():
    match = detect_one("John Smith\n10 Downing Street\nLondon\nSW1A 2AA")
    assert match.text == "10 Downing Street\nLondon\nSW1A 2AA"


def test_windows_line_endings():
    text = "Ship to:\r\nFlat 2\r\n221B Baker Street\r\nLondon\r\nNW1 6XE\r\nUnited Kingdom\r\n\r\nThanks"
    match = detect_one(text)
    assert match.text == "Flat 2\r\n221B Baker Street\r\nLondon\r\nNW1 6XE\r\nUnited Kingdom"
    assert match.address.lines() == ["Flat 2", "221B Baker Street", "London", "NW1 6XE", "United Kingdom"]


@pytest.mark.parametrize(
    ("text", "expected_text"),
    [
        ("请把合同寄到10 Downing Street, London SW1A 2AA，谢谢。", "10 Downing Street, London SW1A 2AA"),
        (
            "收货地址：Flat 2, 221B Baker Street, London NW1 6XE，电话 020 7946 0000",
            "Flat 2, 221B Baker Street, London NW1 6XE",
        ),
        ("我住在伦敦，邮编是SW1A 2AA。", "SW1A 2AA"),
    ],
)
def test_detects_addresses_embedded_in_chinese_text(text, expected_text):
    match = detect_one(text)
    assert match.text == expected_text
    assert text[match.start:match.end] == expected_text


@pytest.mark.parametrize(
    ("text", "expected_text"),
    [
        ("Delivery Address\n10 Downing Street\nLondon\nSW1A 2AA", "10 Downing Street\nLondon\nSW1A 2AA"),
        ("Our Offices\nBuckingham Palace\nLondon\nSW1A 1AA", "Buckingham Palace\nLondon\nSW1A 1AA"),
        ("Dear John, London SW1A 2AA is where we meet", "London SW1A 2AA"),
        ("In 2019 London SW1A 2AA was busy", "London SW1A 2AA"),
    ],
)
def test_labels_and_lead_in_words_are_excluded(text, expected_text):
    assert detect_one(text).text == expected_text


@pytest.mark.parametrize(
    ("text", "expected_text"),
    [
        ("No. 10 Downing Street, London SW1A 2AA", "No. 10 Downing Street, London SW1A 2AA"),
        ("He works at No. 10 Downing Street, London SW1A 2AA", "10 Downing Street, London SW1A 2AA"),
    ],
)
def test_number_label_prefix(text, expected_text):
    match = detect_one(text)
    assert match.text == expected_text
    assert (match.address.building_number, match.address.street) == ("10", "Downing Street")


def test_sentence_boundary_stops_backtracking():
    text = "We like Leeds. Our office is in Manchester M1 1AE now."
    assert detect_one(text).text == "Manchester M1 1AE"


def test_detects_multiple_addresses_in_order():
    text = (
        "We moved from 1 Rose Court, Mill Lane, Kendal LA9 4AB "
        "to 3 Abbey Rd., London NW8 9AY. The warehouse stays at "
        "Unit 7, Trafford Park, Manchester M17 1AB, United Kingdom."
    )
    matches = detect_addresses(text)
    assert [match.text for match in matches] == [
        "1 Rose Court, Mill Lane, Kendal LA9 4AB",
        "3 Abbey Rd., London NW8 9AY",
        "Unit 7, Trafford Park, Manchester M17 1AB, United Kingdom",
    ]
    assert [match.start for match in matches] == sorted(match.start for match in matches)
    for match in matches:
        assert text[match.start:match.end] == match.text


def test_adjacent_postcodes_do_not_overlap():
    matches = detect_addresses("Offices: London SW1A 2AA, Manchester M1 1AE, Leeds LS1 4AP")
    assert [match.text for match in matches] == ["London SW1A 2AA", "Manchester M1 1AE", "Leeds LS1 4AP"]
    assert all(left.end <= right.start for left, right in zip(matches, matches[1:]))


@pytest.mark.parametrize(
    "text",
    [
        "",
        "No address here, just a sentence about London and Leeds.",
        "Order ref AB12 3CD4 shipped.",
        "The meeting is in Room E1 2nd floor.",
        "The meeting is in Room E1 2ND FLOOR.",
        "Call me on 020 7946 0000 at 10:30.",
        "Invoice 2024-001 for 3 items totalling 45 GBP.",
        "Mixed case Sw1a 2Aa is ignored.",
        "1600 Pennsylvania Avenue NW, Washington, DC 20500",
        "Zip 90210 or K1A 0B1 are not UK postcodes.",
    ],
)
def test_no_false_positives(text):
    assert detect_addresses(text) == []
    assert not contains_uk_address(text)


def test_confidence_ranks_full_over_partial_over_postcode_only():
    full = detect_one("Flat 2, 221B Baker Street, London NW1 6XE, UK")
    street = detect_one("10 Downing Street, London SW1A 2AA")
    building = detect_one("Buckingham Palace, London SW1A 1AA")
    partial = detect_one("somewhere in London SW1A 2AA")
    bare = detect_one("the code SW1A 2AA")
    sloppy = detect_one("the code sw1a2aa")
    scores = [match.confidence for match in (full, street, building, partial, bare, sloppy)]
    assert scores == [1.0, 0.95, 0.85, 0.7, 0.5, 0.45]


def test_signals_explain_the_score():
    match = detect_one("10 Downing Street, London SW1A 2AA")
    assert match.signals == ("postcode", "postcode_canonical", "numbered_street", "town", "known_place")
    assert detect_one("the code SW1A 2AA").signals == ("postcode", "postcode_canonical")


def test_min_confidence_filters_results():
    text = "Head office: 10 Downing Street, London SW1A 2AA. Depot postcode: M1 1AE."
    assert len(detect_addresses(text)) == 2
    strict = detect_addresses(text, min_confidence=0.8)
    assert [match.text for match in strict] == ["10 Downing Street, London SW1A 2AA"]
    assert detect_addresses(text, min_confidence=0.99) == []


def test_contains_uk_address_uses_threshold():
    assert contains_uk_address("Ship to 10 Downing Street, London SW1A 2AA")
    assert contains_uk_address("Based in Leeds LS1 4AP")
    assert not contains_uk_address("My postcode is SW1A 2AA")
    assert contains_uk_address("My postcode is SW1A 2AA", min_confidence=0.5)


def test_street_addresses_without_postcode_are_opt_in():
    text = "He lives at 10 Downing Street, London. She lives at 5 Abbey Road in Liverpool."
    assert detect_addresses(text) == []
    matches = detect_addresses(text, require_postcode=False)
    assert [match.text for match in matches] == ["10 Downing Street, London", "5 Abbey Road"]
    assert [match.confidence for match in matches] == [0.45, 0.25]
    assert matches[0].postcode is None
    assert matches[0].address.town == "London"


def test_postcode_less_mode_does_not_duplicate_postcode_matches():
    text = "From 10 Downing Street, London SW1A 2AA to 221B Baker Street, London"
    matches = detect_addresses(text, require_postcode=False)
    assert [match.text for match in matches] == [
        "10 Downing Street, London SW1A 2AA",
        "221B Baker Street, London",
    ]


def test_redact_addresses():
    text = "Send to 10 Downing Street, London SW1A 2AA today, copy to Leeds LS1 4AP."
    assert redact_addresses(text) == "Send to [UK_ADDRESS] today, copy to [UK_ADDRESS]."
    assert redact_addresses(text, replacement="***", min_confidence=0.8) == (
        "Send to *** today, copy to Leeds LS1 4AP."
    )
    assert redact_addresses("nothing here") == "nothing here"


def test_match_to_dict_is_json_serialisable():
    match = detect_one("Ship to 10 Downing Street, London SW1A 2AA")
    payload = json.loads(json.dumps(match.to_dict()))
    assert payload["text"] == "10 Downing Street, London SW1A 2AA"
    assert payload["start"] == 8
    assert payload["end"] == 42
    assert payload["confidence"] == 0.95
    assert payload["address"]["postcode"] == "SW1A 2AA"


def test_long_document_offsets_are_consistent():
    filler = "Lorem ipsum dolor sit amet, consectetur adipiscing elit. " * 20
    text = f"{filler}Deliver to 10 Downing Street, London SW1A 2AA.\n{filler}Then Leeds LS1 4AP."
    matches = detect_addresses(text)
    assert [match.text for match in matches] == ["10 Downing Street, London SW1A 2AA", "Leeds LS1 4AP"]
    for match in matches:
        assert text[match.start:match.end] == match.text


def test_detect_requires_a_string():
    with pytest.raises(TypeError):
        detect_addresses(None)
