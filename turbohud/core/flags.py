"""Countries of TSU's player flags (TS.Flag) and their ISO 3166 codes, for flag icons.

The order is TSU's: a player's `flag` value is the index into FLAGS (0 for none). Read
from the game's metadata (TS.Flag's names, numbered from 0 in order) and matched to
ISO 3166-1 codes; places without one (Northern Cyprus, Somaliland) have None and show
as text.
"""

FLAGS = (
    ('None', None),
    ('Afghanistan', 'AF'),
    ('Aland', 'AX'),
    ('Albania', 'AL'),
    ('Algeria', 'DZ'),
    ('American_Samoa', 'AS'),
    ('Andorra', 'AD'),
    ('Angola', 'AO'),
    ('Anguilla', 'AI'),
    ('Antarctica', 'AQ'),
    ('Antigua_and_Barbuda', 'AG'),
    ('Argentina', 'AR'),
    ('Armenia', 'AM'),
    ('Aruba', 'AW'),
    ('Australia', 'AU'),
    ('Austria', 'AT'),
    ('Azerbaijan', 'AZ'),
    ('Bahrain', 'BH'),
    ('Bangladesh', 'BD'),
    ('Barbados', 'BB'),
    ('Belarus', 'BY'),
    ('Belgium', 'BE'),
    ('Belize', 'BZ'),
    ('Benin', 'BJ'),
    ('Bermuda', 'BM'),
    ('Bhutan', 'BT'),
    ('Bolivia', 'BO'),
    ('Bosnia_and_Herzegovina', 'BA'),
    ('Botswana', 'BW'),
    ('Brazil', 'BR'),
    ('Brunei', 'BN'),
    ('Bulgaria', 'BG'),
    ('Burkina_Faso', 'BF'),
    ('Burundi', 'BI'),
    ('Cambodia', 'KH'),
    ('Cameroon', 'CM'),
    ('Canada', 'CA'),
    ('Cape_Verde', 'CV'),
    ('Cayman_Islands', 'KY'),
    ('Central_African_Republic', 'CF'),
    ('Chad', 'TD'),
    ('Chile', 'CL'),
    ('China', 'CN'),
    ('Colombia', 'CO'),
    ('Comoros', 'KM'),
    ('Congo', 'CG'),
    ('Cook_Islands', 'CK'),
    ('Costa_Rica', 'CR'),
    ('Croatia', 'HR'),
    ('Cuba', 'CU'),
    ('Curacao', 'CW'),
    ('Cyprus', 'CY'),
    ('Czech_Republic', 'CZ'),
    ('Denmark', 'DK'),
    ('Djibouti', 'DJ'),
    ('Dominica', 'DM'),
    ('Dominican_Republic', 'DO'),
    ('DR_Congo', 'CD'),
    ('East_Timor', 'TL'),
    ('Ecuador', 'EC'),
    ('Egypt', 'EG'),
    ('El_Salvador', 'SV'),
    ('Equatorial_Guinea', 'GQ'),
    ('Eritrea', 'ER'),
    ('Estonia', 'EE'),
    ('Ethiopia', 'ET'),
    ('Falkland_Islands', 'FK'),
    ('Faroe_Islands', 'FO'),
    ('Fiji', 'FJ'),
    ('Finland', 'FI'),
    ('France', 'FR'),
    ('French_Polynesia', 'PF'),
    ('Gabon', 'GA'),
    ('Gambia', 'GM'),
    ('Georgia', 'GE'),
    ('Germany', 'DE'),
    ('Ghana', 'GH'),
    ('Greece', 'GR'),
    ('Greenland', 'GL'),
    ('Grenada', 'GD'),
    ('Guam', 'GU'),
    ('Guatemala', 'GT'),
    ('Guernsey', 'GG'),
    ('Guinea', 'GN'),
    ('Guinea_Bissau', 'GW'),
    ('Guyana', 'GY'),
    ('Haiti', 'HT'),
    ('Honduras', 'HN'),
    ('Hong_Kong', 'HK'),
    ('Hungary', 'HU'),
    ('Iceland', 'IS'),
    ('India', 'IN'),
    ('Indonesia', 'ID'),
    ('Iran', 'IR'),
    ('Iraq', 'IQ'),
    ('Ireland', 'IE'),
    ('Isle_of_Man', 'IM'),
    ('Israel', 'IL'),
    ('Italy', 'IT'),
    ('Ivory_Coast', 'CI'),
    ('Jamaica', 'JM'),
    ('Japan', 'JP'),
    ('Jersey', 'JE'),
    ('Jordan', 'JO'),
    ('Kazakhstan', 'KZ'),
    ('Kenya', 'KE'),
    ('Kiribati', 'KI'),
    ('Kosovo', 'XK'),
    ('Kuwait', 'KW'),
    ('Kyrgyzstan', 'KG'),
    ('Laos', 'LA'),
    ('Latvia', 'LV'),
    ('Lebanon', 'LB'),
    ('Lesotho', 'LS'),
    ('Liberia', 'LR'),
    ('Libya', 'LY'),
    ('Liechtenstein', 'LI'),
    ('Lithuania', 'LT'),
    ('Luxembourg', 'LU'),
    ('Macao', 'MO'),
    ('Madagascar', 'MG'),
    ('Malawi', 'MW'),
    ('Malaysia', 'MY'),
    ('Mali', 'ML'),
    ('Malta', 'MT'),
    ('Marshall_Islands', 'MH'),
    ('Mauritania', 'MR'),
    ('Mauritius', 'MU'),
    ('Mexico', 'MX'),
    ('Micronesia', 'FM'),
    ('Moldova', 'MD'),
    ('Monaco', 'MC'),
    ('Mongolia', 'MN'),
    ('Montenegro', 'ME'),
    ('Montserrat', 'MS'),
    ('Morocco', 'MA'),
    ('Mozambique', 'MZ'),
    ('Myanmar', 'MM'),
    ('Namibia', 'NA'),
    ('Nepal', 'NP'),
    ('Netherlands', 'NL'),
    ('New_Caledonia', 'NC'),
    ('New_Zealand', 'NZ'),
    ('Nicaragua', 'NI'),
    ('Niger', 'NE'),
    ('Nigeria', 'NG'),
    ('Niue', 'NU'),
    ('Northern_Cyprus', None),
    ('North_Korea', 'KP'),
    ('North_Macedonia', 'MK'),
    ('Norway', 'NO'),
    ('Oman', 'OM'),
    ('Pakistan', 'PK'),
    ('Palau', 'PW'),
    ('Palestine', 'PS'),
    ('Panama', 'PA'),
    ('Papua_New_Guinea', 'PG'),
    ('Paraguay', 'PY'),
    ('Peru', 'PE'),
    ('Philippines', 'PH'),
    ('Poland', 'PL'),
    ('Portugal', 'PT'),
    ('Puerto_Rico', 'PR'),
    ('Qatar', 'QA'),
    ('Romania', 'RO'),
    ('Russia', 'RU'),
    ('Rwanda', 'RW'),
    ('Saint_Kitts_and_Nevis', 'KN'),
    ('Saint_Lucia', 'LC'),
    ('Saint_Martin', 'MF'),
    ('Saint_Vincent', 'VC'),
    ('Samoa', 'WS'),
    ('San_Marino', 'SM'),
    ('Sao_Tome_and_Principe', 'ST'),
    ('Saudi_Arabia', 'SA'),
    ('Senegal', 'SN'),
    ('Serbia', 'RS'),
    ('Seychelles', 'SC'),
    ('Sierra_Leone', 'SL'),
    ('Singapore', 'SG'),
    ('Sint_Maarten', 'SX'),
    ('Slovakia', 'SK'),
    ('Slovenia', 'SI'),
    ('Solomon_Islands', 'SB'),
    ('Somalia', 'SO'),
    ('Somaliland', None),
    ('South_Africa', 'ZA'),
    ('South_Korea', 'KR'),
    ('South_Sudan', 'SS'),
    ('Spain', 'ES'),
    ('Sri_Lanka', 'LK'),
    ('Sudan', 'SD'),
    ('Suriname', 'SR'),
    ('Swaziland', 'SZ'),
    ('Sweden', 'SE'),
    ('Switzerland', 'CH'),
    ('Syria', 'SY'),
    ('Taiwan', 'TW'),
    ('Tajikistan', 'TJ'),
    ('Tanzania', 'TZ'),
    ('Thailand', 'TH'),
    ('The_Bahamas', 'BS'),
    ('Togo', 'TG'),
    ('Tonga', 'TO'),
    ('Trinidad_and_Tobago', 'TT'),
    ('Tunisia', 'TN'),
    ('Turkey', 'TR'),
    ('Turkmenistan', 'TM'),
    ('Uganda', 'UG'),
    ('Ukraine', 'UA'),
    ('United_Arab_Emirates', 'AE'),
    ('United_Kingdom', 'GB'),
    ('United_States', 'US'),
    ('Uruguay', 'UY'),
    ('Uzbekistan', 'UZ'),
    ('Vanuatu', 'VU'),
    ('Venezuela', 'VE'),
    ('Vietnam', 'VN'),
    ('Western_Sahara', 'EH'),
    ('Yemen', 'YE'),
    ('Zambia', 'ZM'),
    ('Zimbabwe', 'ZW'),
)


# A driver who has crossed the finish line: the checkered flag in place of their country's in the standings (asked
# for by the user on 2026-12-10, always). Not an ISO code (those are two letters): the painter draws it itself.
CHECKERED = 'FINISHED'


CARRIED = 'CARRIES '  # before '#rrggbb': the flag of capture the flag a driver carries, in that colour (carried_mark)


def carried_mark(colour):
    """What stands in a driver's flag's place in the standings while they carry a flag (the user, 2026-12-23)."""
    return f'{CARRIED}{colour}'


def row_flag(value, finished=False):
    """What a standings row shows as a driver's flag: CHECKERED once they have finished, else their country's code
    (flag_code) or its text stand-in (flag_text)."""
    if finished:
        return CHECKERED
    return flag_code(value) or flag_text(value)


def flag_code(value):
    """The ISO code ('DE') for a TS.Flag value, or None (no flag, or none exists)."""
    if not isinstance(value, int) or not 0 < value < len(FLAGS):
        return None
    return FLAGS[value][1]


def flag_name(value):
    """TSU's name for a TS.Flag value ('Germany'), or None."""
    if not isinstance(value, int) or not 0 < value < len(FLAGS):
        return None
    return FLAGS[value][0].replace('_', ' ')


def flag_emoji(code):
    """The flag emoji for an ISO code: two regional indicator letters."""
    return ''.join(chr(0x1F1E6 + ord(letter) - ord('A')) for letter in code.upper())


def flag_text(value):
    """What stands for a flag in a font without flag icons: the code, or the start of
    the country's name where there is no code."""
    code = flag_code(value)
    if code:
        return code
    if not isinstance(value, int) or not 0 < value < len(FLAGS):
        return ''
    name = FLAGS[value][0]
    return TEXT_FLAGS.get(name, name[:3].upper())  # three letters: never taken for an ISO code


TEXT_FLAGS = {'Northern_Cyprus': 'NCY', 'Somaliland': 'SOL'}  # places without an ISO code
