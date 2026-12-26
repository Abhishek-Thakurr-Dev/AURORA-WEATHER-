import unicodedata


def clean_city(text: str) -> str:
    """Validate a place query while keeping international names and India PINs."""
    city = unicodedata.normalize("NFC", " ".join((text or "").split()).strip(" ,"))
    if not city:
        raise ValueError("Please enter a city name.")
    if len(city) > 80:
        raise ValueError("That does not look like a city name.")
    if city.isascii() and city.isdigit() and len(city) == 6:
        return city
    if not any(unicodedata.category(char).startswith("L") for char in city):
        raise ValueError("Enter a place name or a six-digit India PIN code.")
    if any(unicodedata.category(char)[0] not in "LMNZP" for char in city):
        raise ValueError("Place names cannot contain emoji or invisible control characters.")
    if any(char in city for char in "<>{}[]&=?#/\\"):
        raise ValueError("City names cannot contain special symbols.")
    return city
