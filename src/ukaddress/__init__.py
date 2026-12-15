"""英国地址检测：邮编校验、地址解析与自由文本中的地址识别。"""

from .detector import (
    AddressMatch,
    contains_uk_address,
    detect_addresses,
    redact_addresses,
)
from .parser import Address, parse_address
from .postcode import (
    InvalidPostcodeError,
    Postcode,
    PostcodeMatch,
    find_postcodes,
    is_valid_postcode,
    normalise_postcode,
    parse_postcode,
)

__version__ = "0.1.0"

__all__ = [
    "Address",
    "AddressMatch",
    "InvalidPostcodeError",
    "Postcode",
    "PostcodeMatch",
    "contains_uk_address",
    "detect_addresses",
    "find_postcodes",
    "is_valid_postcode",
    "normalise_postcode",
    "parse_address",
    "parse_postcode",
    "redact_addresses",
    "__version__",
]
