"""英国地址检测所用的静态参考数据。"""

from __future__ import annotations

POSTCODE_AREAS: dict[str, str] = {
    "AB": "Aberdeen",
    "AL": "St Albans",
    "B": "Birmingham",
    "BA": "Bath",
    "BB": "Blackburn",
    "BD": "Bradford",
    "BH": "Bournemouth",
    "BL": "Bolton",
    "BN": "Brighton",
    "BR": "Bromley",
    "BS": "Bristol",
    "BT": "Belfast",
    "CA": "Carlisle",
    "CB": "Cambridge",
    "CF": "Cardiff",
    "CH": "Chester",
    "CM": "Chelmsford",
    "CO": "Colchester",
    "CR": "Croydon",
    "CT": "Canterbury",
    "CV": "Coventry",
    "CW": "Crewe",
    "DA": "Dartford",
    "DD": "Dundee",
    "DE": "Derby",
    "DG": "Dumfries",
    "DH": "Durham",
    "DL": "Darlington",
    "DN": "Doncaster",
    "DT": "Dorchester",
    "DY": "Dudley",
    "E": "London E",
    "EC": "London EC",
    "EH": "Edinburgh",
    "EN": "Enfield",
    "EX": "Exeter",
    "FK": "Falkirk",
    "FY": "Blackpool",
    "G": "Glasgow",
    "GL": "Gloucester",
    "GU": "Guildford",
    "GY": "Guernsey",
    "HA": "Harrow",
    "HD": "Huddersfield",
    "HG": "Harrogate",
    "HP": "Hemel Hempstead",
    "HR": "Hereford",
    "HS": "Outer Hebrides",
    "HU": "Hull",
    "HX": "Halifax",
    "IG": "Ilford",
    "IM": "Isle of Man",
    "IP": "Ipswich",
    "IV": "Inverness",
    "JE": "Jersey",
    "KA": "Kilmarnock",
    "KT": "Kingston upon Thames",
    "KW": "Kirkwall",
    "KY": "Kirkcaldy",
    "L": "Liverpool",
    "LA": "Lancaster",
    "LD": "Llandrindod Wells",
    "LE": "Leicester",
    "LL": "Llandudno",
    "LN": "Lincoln",
    "LS": "Leeds",
    "LU": "Luton",
    "M": "Manchester",
    "ME": "Medway",
    "MK": "Milton Keynes",
    "ML": "Motherwell",
    "N": "London N",
    "NE": "Newcastle upon Tyne",
    "NG": "Nottingham",
    "NN": "Northampton",
    "NP": "Newport",
    "NR": "Norwich",
    "NW": "London NW",
    "OL": "Oldham",
    "OX": "Oxford",
    "PA": "Paisley",
    "PE": "Peterborough",
    "PH": "Perth",
    "PL": "Plymouth",
    "PO": "Portsmouth",
    "PR": "Preston",
    "RG": "Reading",
    "RH": "Redhill",
    "RM": "Romford",
    "S": "Sheffield",
    "SA": "Swansea",
    "SE": "London SE",
    "SG": "Stevenage",
    "SK": "Stockport",
    "SL": "Slough",
    "SM": "Sutton",
    "SN": "Swindon",
    "SO": "Southampton",
    "SP": "Salisbury",
    "SR": "Sunderland",
    "SS": "Southend-on-Sea",
    "ST": "Stoke-on-Trent",
    "SW": "London SW",
    "SY": "Shrewsbury",
    "TA": "Taunton",
    "TD": "Galashiels",
    "TF": "Telford",
    "TN": "Tonbridge",
    "TQ": "Torquay",
    "TR": "Truro",
    "TS": "Cleveland",
    "TW": "Twickenham",
    "UB": "Southall",
    "W": "London W",
    "WA": "Warrington",
    "WC": "London WC",
    "WD": "Watford",
    "WF": "Wakefield",
    "WN": "Wigan",
    "WR": "Worcester",
    "WS": "Walsall",
    "WV": "Wolverhampton",
    "YO": "York",
    "ZE": "Lerwick",
}

LONDON_AREAS = frozenset({"E", "EC", "N", "NW", "SE", "SW", "W", "WC"})

SCOTLAND_AREAS = frozenset(
    {
        "AB", "DD", "DG", "EH", "FK", "G", "HS", "IV",
        "KA", "KW", "KY", "ML", "PA", "PH", "TD", "ZE",
    }
)

WALES_AREAS = frozenset({"CF", "LD", "LL", "NP", "SA"})

NORTHERN_IRELAND_AREAS = frozenset({"BT"})

CROWN_DEPENDENCY_AREAS: dict[str, str] = {
    "GY": "Guernsey",
    "JE": "Jersey",
    "IM": "Isle of Man",
}

CROSS_BORDER_AREAS = frozenset({"CH", "DG", "HR", "LD", "NP", "SY", "TD"})

STRONG_STREET_TYPES = frozenset(
    {
        "street", "road", "avenue", "lane", "close", "drive", "way", "place",
        "square", "crescent", "terrace", "gardens", "grove", "row", "walk",
        "mews", "boulevard",
    }
)

STREET_ABBREVIATIONS: dict[str, str] = {
    "st": "street",
    "rd": "road",
    "ave": "avenue",
    "ln": "lane",
    "cl": "close",
    "dr": "drive",
    "pl": "place",
    "sq": "square",
    "cres": "crescent",
    "terr": "terrace",
    "gdns": "gardens",
}

WEAK_STREET_TYPES = frozenset(
    {
        "hill", "park", "green", "gate", "end", "wharf", "court", "bridge",
        "bank", "view", "vale", "fields", "common", "heights", "rise",
        "parade", "yard", "quay", "broadway", "circus", "embankment",
        "passage", "alley", "approach", "chase", "meadow", "meadows",
        "highway", "esplanade", "promenade", "croft", "mount",
    }
)

BUILDING_KEYWORDS = frozenset(
    {
        "house", "palace", "tower", "towers", "hall", "court", "castle",
        "building", "buildings", "cottage", "cottages", "farm", "lodge",
        "manor", "centre", "center", "abbey", "cathedral", "church",
        "hospital", "school", "college", "university", "hotel", "station",
        "museum", "library", "works", "mill", "villa", "villas", "chambers",
        "arms", "inn", "rectory", "vicarage", "barn", "grange", "chapel",
        "priory", "mansion", "mansions", "apartments", "flats", "estate",
        "park", "plaza", "exchange", "arcade", "wharf", "quay", "yard",
        "studios", "gallery", "theatre", "stadium", "airport", "ltd",
        "limited", "plc", "llp", "surgery", "pharmacy",
        "bank", "market", "club", "institute", "academy", "nursery",
        "bungalow", "campus",
    }
)

COUNTRIES: dict[str, str] = {
    "uk": "United Kingdom",
    "united kingdom": "United Kingdom",
    "great britain": "United Kingdom",
    "gb": "United Kingdom",
    "england": "England",
    "scotland": "Scotland",
    "wales": "Wales",
    "northern ireland": "Northern Ireland",
}

COUNTRY_SPELLINGS = (
    "United Kingdom",
    "Northern Ireland",
    "Great Britain",
    "England",
    "Scotland",
    "Wales",
    "U.K.",
    "UK",
    "GB",
)

COUNTIES = frozenset(
    {
        "bedfordshire", "berkshire", "buckinghamshire", "cambridgeshire",
        "cheshire", "cornwall", "cumbria", "derbyshire", "devon", "dorset",
        "county durham", "east sussex", "west sussex", "essex",
        "gloucestershire", "greater london", "greater manchester",
        "hampshire", "herefordshire", "hertfordshire", "isle of wight",
        "kent", "lancashire", "leicestershire", "lincolnshire", "merseyside",
        "middlesex", "norfolk", "northamptonshire", "northumberland",
        "nottinghamshire", "oxfordshire", "rutland", "shropshire",
        "somerset", "staffordshire", "suffolk", "surrey", "tyne and wear",
        "warwickshire", "west midlands", "wiltshire", "worcestershire",
        "north yorkshire", "south yorkshire", "west yorkshire",
        "east yorkshire", "east riding of yorkshire",
        "beds", "berks", "bucks", "cambs", "glos", "hants", "herts", "lancs",
        "leics", "lincs", "northants", "notts", "oxon", "salop", "staffs",
        "wilts", "worcs", "middx",
        "clwyd", "dyfed", "gwent", "gwynedd", "powys", "mid glamorgan",
        "south glamorgan", "west glamorgan", "vale of glamorgan", "anglesey",
        "carmarthenshire", "ceredigion", "denbighshire", "flintshire",
        "monmouthshire", "pembrokeshire",
        "aberdeenshire", "angus", "argyll and bute", "ayrshire", "fife",
        "lanarkshire", "midlothian", "east lothian", "west lothian", "moray",
        "perthshire", "renfrewshire", "scottish borders",
        "dumfries and galloway", "orkney", "shetland", "stirlingshire",
        "county antrim", "county armagh", "county down", "county fermanagh",
        "county londonderry", "county tyrone",
    }
)

MAJOR_TOWNS = frozenset(
    {
        "london", "birmingham", "manchester", "leeds", "glasgow", "edinburgh",
        "liverpool", "bristol", "sheffield", "cardiff", "belfast",
        "newcastle upon tyne", "newcastle", "nottingham", "leicester",
        "coventry", "bradford", "hull", "kingston upon hull",
        "stoke-on-trent", "stoke on trent", "wolverhampton", "plymouth",
        "southampton", "reading", "derby", "swansea", "aberdeen", "dundee",
        "oxford", "cambridge", "york", "brighton", "portsmouth", "norwich",
        "luton", "milton keynes", "swindon", "bournemouth", "peterborough",
        "sunderland", "ipswich", "exeter", "bath", "chester", "durham",
        "inverness", "lancaster", "lincoln", "preston", "salford",
        "wakefield", "worcester", "gloucester", "carlisle", "canterbury",
        "winchester", "truro", "newport", "stirling", "perth", "londonderry",
        "lisburn", "newry", "armagh", "bangor", "st albans", "salisbury",
        "hereford", "lichfield", "chichester", "ripon", "chelmsford",
        "colchester", "doncaster", "southend-on-sea", "wrexham",
        "dunfermline", "guildford", "northampton", "middlesbrough",
        "blackpool", "bolton", "huddersfield", "slough", "watford",
        "warrington", "telford", "stockport", "croydon", "harrogate",
        "cheltenham", "blackburn", "oldham", "rochdale", "wigan", "paisley",
        "falkirk", "kirkcaldy", "st helens", "st andrews",
    }
)

PLACE_PREFIX_WORDS = frozenset(
    {
        "north", "south", "east", "west", "central", "greater", "inner",
        "outer", "new", "old", "upper", "lower", "great", "little",
    }
)

PLACE_CONNECTORS = frozenset(
    {"of", "the", "upon", "on", "under", "le", "de", "la", "super", "and", "cum", "next", "&"}
)

LEAD_IN_WORDS = frozenset(
    {
        "visit", "see", "send", "please", "contact", "meet", "find",
        "welcome", "dear", "hello", "hi", "note", "our", "my", "his", "her",
        "their", "your", "we", "i", "it", "is", "at", "to", "from", "in",
        "on", "near", "via", "for", "with", "and", "or", "but", "also",
        "then",
    }
)

SENTENCE_ABBREVIATIONS = frozenset(
    {
        "st", "rd", "ave", "ln", "cl", "dr", "pl", "sq", "cres", "terr",
        "gdns", "ct", "mt", "nr", "no", "apt", "co", "ltd", "bldg",
    }
)
