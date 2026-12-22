"""ISO 3166 two-letter country codes → (name, region), for the Breach Wire collector (spec 029).

Names follow the ones already used in published Breach Wire issues ("United States",
"Czechia", "Türkiye", "DR Congo"…) so Trends and the gang profiles count them as one.
Regions are the fixed list in add_breachwire.REGIONS. The flag is built from the code.
A code that isn't here counts as Unattributed: never guessed.
"""
from __future__ import annotations

NA, LA, EU, ME, AF, AS, OC = ("North America", "Latin America & Caribbean", "Europe", "Middle East",
                              "Africa", "Asia", "Oceania")

UNATTRIBUTED_NAME = "Country not disclosed"
UNATTRIBUTED_FLAG = "🏳️"

_TABLE = {
    # North America
    "US": ("United States", NA), "CA": ("Canada", NA), "GL": ("Greenland", NA), "BM": ("Bermuda", NA),
    "PM": ("Saint Pierre and Miquelon", NA),
    # Latin America & Caribbean
    "MX": ("Mexico", LA), "GT": ("Guatemala", LA), "BZ": ("Belize", LA), "SV": ("El Salvador", LA), "HN": ("Honduras", LA),
    "NI": ("Nicaragua", LA), "CR": ("Costa Rica", LA), "PA": ("Panama", LA), "CO": ("Colombia", LA), "VE": ("Venezuela", LA),
    "EC": ("Ecuador", LA), "PE": ("Peru", LA), "BO": ("Bolivia", LA), "CL": ("Chile", LA), "AR": ("Argentina", LA),
    "UY": ("Uruguay", LA), "PY": ("Paraguay", LA), "BR": ("Brazil", LA), "GY": ("Guyana", LA), "SR": ("Suriname", LA),
    "GF": ("French Guiana", LA), "CU": ("Cuba", LA), "JM": ("Jamaica", LA), "HT": ("Haiti", LA),
    "DO": ("Dominican Republic", LA), "PR": ("Puerto Rico", LA), "BS": ("Bahamas", LA), "BB": ("Barbados", LA),
    "TT": ("Trinidad and Tobago", LA), "AG": ("Antigua and Barbuda", LA), "DM": ("Dominica", LA), "GD": ("Grenada", LA),
    "KN": ("Saint Kitts and Nevis", LA), "LC": ("Saint Lucia", LA), "VC": ("Saint Vincent and the Grenadines", LA),
    "AI": ("Anguilla", LA), "AW": ("Aruba", LA), "CW": ("Curaçao", LA), "SX": ("Sint Maarten", LA), "MF": ("Saint Martin", LA),
    "BL": ("Saint Barthélemy", LA), "GP": ("Guadeloupe", LA), "MQ": ("Martinique", LA), "KY": ("Cayman Islands", LA),
    "TC": ("Turks and Caicos Islands", LA), "VG": ("British Virgin Islands", LA), "VI": ("US Virgin Islands", LA),
    "MS": ("Montserrat", LA), "BQ": ("Caribbean Netherlands", LA), "FK": ("Falkland Islands", LA),
    # Europe
    "GB": ("United Kingdom", EU), "IE": ("Ireland", EU), "FR": ("France", EU), "DE": ("Germany", EU), "NL": ("Netherlands", EU),
    "BE": ("Belgium", EU), "LU": ("Luxembourg", EU), "CH": ("Switzerland", EU), "AT": ("Austria", EU), "LI": ("Liechtenstein", EU),
    "MC": ("Monaco", EU), "AD": ("Andorra", EU), "ES": ("Spain", EU), "PT": ("Portugal", EU), "IT": ("Italy", EU),
    "SM": ("San Marino", EU), "VA": ("Vatican City", EU), "MT": ("Malta", EU), "GR": ("Greece", EU), "CY": ("Cyprus", EU),
    "SE": ("Sweden", EU), "NO": ("Norway", EU), "DK": ("Denmark", EU), "FI": ("Finland", EU), "IS": ("Iceland", EU),
    "FO": ("Faroe Islands", EU), "AX": ("Åland Islands", EU), "EE": ("Estonia", EU), "LV": ("Latvia", EU), "LT": ("Lithuania", EU),
    "PL": ("Poland", EU), "CZ": ("Czechia", EU), "SK": ("Slovakia", EU), "HU": ("Hungary", EU), "SI": ("Slovenia", EU),
    "HR": ("Croatia", EU), "BA": ("Bosnia and Herzegovina", EU), "RS": ("Serbia", EU), "ME": ("Montenegro", EU),
    "XK": ("Kosovo", EU), "MK": ("North Macedonia", EU), "AL": ("Albania", EU), "BG": ("Bulgaria", EU), "RO": ("Romania", EU),
    "MD": ("Moldova", EU), "UA": ("Ukraine", EU), "BY": ("Belarus", EU), "RU": ("Russia", EU), "TR": ("Türkiye", EU),
    "GI": ("Gibraltar", EU), "IM": ("Isle of Man", EU), "JE": ("Jersey", EU), "GG": ("Guernsey", EU),
    # Middle East
    "IL": ("Israel", ME), "PS": ("Palestine", ME), "JO": ("Jordan", ME), "LB": ("Lebanon", ME), "SY": ("Syria", ME),
    "IQ": ("Iraq", ME), "IR": ("Iran", ME), "SA": ("Saudi Arabia", ME), "AE": ("United Arab Emirates", ME), "QA": ("Qatar", ME),
    "BH": ("Bahrain", ME), "KW": ("Kuwait", ME), "OM": ("Oman", ME), "YE": ("Yemen", ME),
    # Africa
    "EG": ("Egypt", AF), "LY": ("Libya", AF), "TN": ("Tunisia", AF), "DZ": ("Algeria", AF), "MA": ("Morocco", AF),
    "EH": ("Western Sahara", AF), "MR": ("Mauritania", AF), "ML": ("Mali", AF), "NE": ("Niger", AF), "TD": ("Chad", AF),
    "SD": ("Sudan", AF), "SS": ("South Sudan", AF), "ER": ("Eritrea", AF), "DJ": ("Djibouti", AF), "ET": ("Ethiopia", AF),
    "SO": ("Somalia", AF), "KE": ("Kenya", AF), "UG": ("Uganda", AF), "RW": ("Rwanda", AF), "BI": ("Burundi", AF),
    "TZ": ("Tanzania", AF), "SN": ("Senegal", AF), "GM": ("Gambia", AF), "GW": ("Guinea-Bissau", AF), "GN": ("Guinea", AF),
    "SL": ("Sierra Leone", AF), "LR": ("Liberia", AF), "CI": ("Côte d'Ivoire", AF), "BF": ("Burkina Faso", AF),
    "GH": ("Ghana", AF), "TG": ("Togo", AF), "BJ": ("Benin", AF), "NG": ("Nigeria", AF), "CM": ("Cameroon", AF),
    "CF": ("Central African Republic", AF), "GQ": ("Equatorial Guinea", AF), "GA": ("Gabon", AF), "CG": ("Congo", AF),
    "CD": ("DR Congo", AF), "AO": ("Angola", AF), "ZM": ("Zambia", AF), "ZW": ("Zimbabwe", AF), "MW": ("Malawi", AF),
    "MZ": ("Mozambique", AF), "NA": ("Namibia", AF), "BW": ("Botswana", AF), "ZA": ("South Africa", AF), "LS": ("Lesotho", AF),
    "SZ": ("Eswatini", AF), "MG": ("Madagascar", AF), "MU": ("Mauritius", AF), "SC": ("Seychelles", AF), "KM": ("Comoros", AF),
    "CV": ("Cabo Verde", AF), "ST": ("São Tomé and Príncipe", AF), "RE": ("Réunion", AF), "YT": ("Mayotte", AF),
    # Asia
    "CN": ("China", AS), "HK": ("Hong Kong", AS), "MO": ("Macao", AS), "TW": ("Taiwan", AS), "JP": ("Japan", AS),
    "KR": ("South Korea", AS), "KP": ("North Korea", AS), "MN": ("Mongolia", AS), "IN": ("India", AS), "PK": ("Pakistan", AS),
    "BD": ("Bangladesh", AS), "LK": ("Sri Lanka", AS), "NP": ("Nepal", AS), "BT": ("Bhutan", AS), "MV": ("Maldives", AS),
    "AF": ("Afghanistan", AS), "KZ": ("Kazakhstan", AS), "UZ": ("Uzbekistan", AS), "TM": ("Turkmenistan", AS),
    "KG": ("Kyrgyzstan", AS), "TJ": ("Tajikistan", AS), "AM": ("Armenia", AS), "AZ": ("Azerbaijan", AS), "GE": ("Georgia", AS),
    "MM": ("Myanmar", AS), "TH": ("Thailand", AS), "LA": ("Laos", AS), "KH": ("Cambodia", AS), "VN": ("Vietnam", AS),
    "MY": ("Malaysia", AS), "SG": ("Singapore", AS), "BN": ("Brunei", AS), "ID": ("Indonesia", AS), "PH": ("Philippines", AS),
    "TL": ("Timor-Leste", AS),
    # Oceania
    "AU": ("Australia", OC), "NZ": ("New Zealand", OC), "PG": ("Papua New Guinea", OC), "FJ": ("Fiji", OC),
    "SB": ("Solomon Islands", OC), "VU": ("Vanuatu", OC), "NC": ("New Caledonia", OC), "PF": ("French Polynesia", OC),
    "WS": ("Samoa", OC), "TO": ("Tonga", OC), "KI": ("Kiribati", OC), "TV": ("Tuvalu", OC), "NR": ("Nauru", OC),
    "FM": ("Micronesia", OC), "MH": ("Marshall Islands", OC), "PW": ("Palau", OC), "GU": ("Guam", OC),
    "MP": ("Northern Mariana Islands", OC), "AS": ("American Samoa", OC), "CK": ("Cook Islands", OC), "NU": ("Niue", OC),
    "WF": ("Wallis and Futuna", OC), "NF": ("Norfolk Island", OC),
}


def flag(code: str) -> str:
    """The flag emoji for a two-letter code (regional indicator letters)."""
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in code)


def lookup(code: object) -> tuple[str, str, str] | None:
    """(name, flag, region) for a known code, else None (the caller counts it as Unattributed)."""
    if not isinstance(code, str):
        return None
    code = code.strip().upper()
    if code not in _TABLE:
        return None
    name, region = _TABLE[code]
    return name, flag(code), region


def codes() -> list[str]:
    return sorted(_TABLE)
