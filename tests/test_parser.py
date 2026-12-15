import pytest

from ukaddress import Address, parse_address


def fields(raw):
    return {name: value for name, value in parse_address(raw).to_dict().items() if value}


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (
            "10 Downing Street, London SW1A 2AA",
            {"building_number": "10", "street": "Downing Street", "town": "London", "postcode": "SW1A 2AA"},
        ),
        (
            "Flat 2\n221B Baker Street\nLondon\nNW1 6XE\nUnited Kingdom",
            {
                "sub_building": "Flat 2",
                "building_number": "221B",
                "street": "Baker Street",
                "town": "London",
                "postcode": "NW1 6XE",
                "country": "United Kingdom",
            },
        ),
        (
            "Flat 3, 12 Hill Street, Mayfair, London W1J 5LS",
            {
                "sub_building": "Flat 3",
                "building_number": "12",
                "street": "Hill Street",
                "locality": "Mayfair",
                "town": "London",
                "postcode": "W1J 5LS",
            },
        ),
        (
            "Rose Cottage, 12 Mill Lane, Ambleside, Cumbria LA22 9DH",
            {
                "building_name": "Rose Cottage",
                "building_number": "12",
                "street": "Mill Lane",
                "town": "Ambleside",
                "county": "Cumbria",
                "postcode": "LA22 9DH",
            },
        ),
        (
            "Buckingham Palace, London SW1A 1AA",
            {"building_name": "Buckingham Palace", "town": "London", "postcode": "SW1A 1AA"},
        ),
        (
            "Edinburgh Castle, Castlehill, Edinburgh EH1 2NG, Scotland",
            {
                "building_name": "Edinburgh Castle",
                "locality": "Castlehill",
                "town": "Edinburgh",
                "postcode": "EH1 2NG",
                "country": "Scotland",
            },
        ),
        (
            "Cardiff Castle, Castle Street, Cardiff CF10 3RB, Wales",
            {
                "building_name": "Cardiff Castle",
                "street": "Castle Street",
                "town": "Cardiff",
                "postcode": "CF10 3RB",
                "country": "Wales",
            },
        ),
        (
            "Acme Ltd, 3rd Floor, 12 - 14 King Street, Mayfair, London, W1 1AA, United Kingdom",
            {
                "sub_building": "3rd Floor",
                "building_name": "Acme Ltd",
                "building_number": "12-14",
                "street": "King Street",
                "locality": "Mayfair",
                "town": "London",
                "postcode": "W1 1AA",
                "country": "United Kingdom",
            },
        ),
        (
            "Unit 5, Riverside Business Park, Mill Road, Leeds LS1 4AP",
            {
                "sub_building": "Unit 5",
                "building_name": "Riverside Business Park",
                "street": "Mill Road",
                "town": "Leeds",
                "postcode": "LS1 4AP",
            },
        ),
        (
            "PO Box 123, Leeds LS1 1AA",
            {"po_box": "PO Box 123", "town": "Leeds", "postcode": "LS1 1AA"},
        ),
        (
            "1 Rose Court, Mill Lane, Kendal LA9 4AB",
            {"building_number": "1", "street": "Rose Court, Mill Lane", "town": "Kendal", "postcode": "LA9 4AB"},
        ),
        (
            "10, Downing Street, London, SW1A 2AA",
            {"building_number": "10", "street": "Downing Street", "town": "London", "postcode": "SW1A 2AA"},
        ),
        (
            "10 downing street, london, sw1a2aa",
            {"building_number": "10", "street": "downing street", "town": "london", "postcode": "SW1A 2AA"},
        ),
    ],
)
def test_parse_structured_addresses(raw, expected):
    assert fields(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (
            "10 Downing Street London SW1A 2AA",
            {"building_number": "10", "street": "Downing Street", "town": "London", "postcode": "SW1A 2AA"},
        ),
        (
            "Flat 2 221B Baker Street London NW1 6XE",
            {
                "sub_building": "Flat 2",
                "building_number": "221B",
                "street": "Baker Street",
                "town": "London",
                "postcode": "NW1 6XE",
            },
        ),
        (
            "Buckingham Palace London SW1A 1AA",
            {"building_name": "Buckingham Palace", "town": "London", "postcode": "SW1A 1AA"},
        ),
        (
            "12 Station Rd. Sevenoaks Kent TN13 1AA",
            {
                "building_number": "12",
                "street": "Station Rd.",
                "town": "Sevenoaks",
                "county": "Kent",
                "postcode": "TN13 1AA",
            },
        ),
        (
            "10 Baker St Ambleside LA22 9DH",
            {"building_number": "10", "street": "Baker St", "town": "Ambleside", "postcode": "LA22 9DH"},
        ),
        (
            "5 Herne Hill London SE24 9NE",
            {"building_number": "5", "street": "Herne Hill", "town": "London", "postcode": "SE24 9NE"},
        ),
        (
            "1 Grey Street Newcastle upon Tyne NE1 6EE UK",
            {
                "building_number": "1",
                "street": "Grey Street",
                "town": "Newcastle upon Tyne",
                "postcode": "NE1 6EE",
                "country": "United Kingdom",
            },
        ),
    ],
)
def test_parse_addresses_without_commas(raw, expected):
    assert fields(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (
            "12 St James's Street, London SW1A 1ER",
            {"building_number": "12", "street": "St James's Street", "town": "London", "postcode": "SW1A 1ER"},
        ),
        (
            "12-14 High St., St Albans, Herts AL1 3AA",
            {
                "building_number": "12-14",
                "street": "High St.",
                "town": "St Albans",
                "county": "Herts",
                "postcode": "AL1 3AA",
            },
        ),
        (
            "12 High Street Lytham St Annes FY8 1AA",
            {"building_number": "12", "street": "High Street", "town": "Lytham St Annes", "postcode": "FY8 1AA"},
        ),
        ("Lytham St Annes", {"town": "Lytham St Annes"}),
        (
            "5 Notting Hill Gate, London W11 3JE",
            {"building_number": "5", "street": "Notting Hill Gate", "town": "London", "postcode": "W11 3JE"},
        ),
        (
            "1 Canada Square, Canary Wharf, London E14 5AB",
            {
                "building_number": "1",
                "street": "Canada Square",
                "locality": "Canary Wharf",
                "town": "London",
                "postcode": "E14 5AB",
            },
        ),
    ],
)
def test_parse_handles_saint_and_weak_street_words(raw, expected):
    assert fields(raw) == expected


@pytest.mark.parametrize(
    ("suffix", "country"),
    [
        (", UK", "United Kingdom"),
        (", U.K.", "United Kingdom"),
        (" United Kingdom", "United Kingdom"),
        (", Great Britain", "United Kingdom"),
        ("\nENGLAND", "England"),
        (", Northern Ireland", "Northern Ireland"),
    ],
)
def test_parse_recognises_country_spellings(suffix, country):
    address = parse_address(f"1 Example Road, Belfast BT1 5GS{suffix}")
    assert address.country == country
    assert address.town == "Belfast"
    assert str(address.postcode) == "BT1 5GS"


@pytest.mark.parametrize(
    ("raw", "county"),
    [
        ("10 High Street, Guildford, Surrey GU1 3AA", "Surrey"),
        ("10 High Street, Durham, Co. Durham DH1 3AA", "Co. Durham"),
        ("10 High Street, Gateshead, Tyne & Wear NE8 1AA", "Tyne & Wear"),
        ("10 High Street, Beverley, East Riding of Yorkshire HU17 8AA", "East Riding of Yorkshire"),
    ],
)
def test_parse_recognises_counties(raw, county):
    address = parse_address(raw)
    assert address.county == county
    assert address.street == "High Street"
    assert address.town == raw.split(", ")[1]


def test_parse_without_postcode():
    assert fields("10 Downing Street, London") == {
        "building_number": "10",
        "street": "Downing Street",
        "town": "London",
    }
    assert fields("10 Downing Street") == {"building_number": "10", "street": "Downing Street"}


@pytest.mark.parametrize("label", ["No. 10", "No 10", "no.10", "Number 10"])
def test_parse_strips_number_label(label):
    address = parse_address(f"{label} Downing Street, London SW1A 2AA")
    assert (address.building_number, address.street) == ("10", "Downing Street")


def test_parse_floor_and_flat_combination():
    address = parse_address("Ground Floor Flat, 7 Queen's Gardens, Brighton BN1 4AR")
    assert address.sub_building == "Ground Floor Flat"
    assert (address.building_number, address.street, address.town) == ("7", "Queen's Gardens", "Brighton")


def test_parse_empty_and_minimal_inputs():
    assert fields("") == {}
    assert fields("   \n ,, ") == {}
    assert fields("SW1A 2AA") == {"postcode": "SW1A 2AA"}
    assert fields("London") == {"town": "London"}
    assert fields("Kent") == {"county": "Kent"}


def test_parse_keeps_raw_input():
    raw = "10 Downing Street,\nLondon SW1A 2AA"
    assert parse_address(raw).raw == raw


def test_parse_requires_a_string():
    with pytest.raises(TypeError):
        parse_address(None)


def test_address_lines_and_completeness():
    address = parse_address("flat 2, 221B Baker Street, London nw16xe, UK")
    assert address.lines() == ["flat 2", "221B Baker Street", "London", "NW1 6XE", "United Kingdom"]
    assert address.has_premise
    assert address.is_complete


def test_incomplete_addresses():
    assert not parse_address("London SW1A 2AA").is_complete
    assert not parse_address("10 Downing Street, London").is_complete
    assert not parse_address("SW1A 2AA").has_premise


def test_to_dict_has_stable_keys():
    assert list(Address(raw="").to_dict()) == [
        "sub_building",
        "po_box",
        "building_name",
        "building_number",
        "street",
        "locality",
        "town",
        "county",
        "postcode",
        "country",
    ]
