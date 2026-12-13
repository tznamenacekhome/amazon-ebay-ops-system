import re


LEADING_SYSTEM_ALIASES = [
    "Nintendo Switch 2",
    "Nintendo Switch",
    "Nintendo 3DS",
    "Nintendo DS",
    "Nintendo Wii U",
    "Nintendo Wii",
    "Playstation 5",
    "PlayStation 5",
    "Playstation 4",
    "PlayStation 4",
    "Playstation 3",
    "PlayStation 3",
    "Playstation 2",
    "PlayStation 2",
    "Xbox Series X",
    "Xbox Series S",
    "Xbox One",
    "Xbox 360",
    "Gamecube",
    "Nintendo 64",
    "Super Nintendo",
    "PS Vita",
    "Switch 2",
    "Switch",
    "PS5",
    "PS4",
    "PS3",
    "PS2",
    "PSP",
    "NES",
    "DS",
    "PC",
    "Wii U",
    "Wii",
    "Xbox",
]

NOISE_PHRASES = [
    "new:",
    "brand new and sealed",
    "brand new & sealed",
    "brand new sealed",
    "brand new / sealed",
    "brand new/sealed",
    "brand new factory sealed read",
    "brand new factory sealed",
    "brand new",
    "factory sealed",
    "new and sealed",
    "new & sealed",
    "free shipping",
    "free us shipping",
    "fast shipping",
    "fast slipping",
    "ships fast",
    "please read",
    "read description",
    "new sealed",
    "still sealed",
    "sealed new",
    "new unopened",
    "1st printing",
    "first printing",
    "unopened",
    "complete with manual tested works",
    "complete with manual",
    "tested works",
    "complete video game",
    "multiplayer music game",
    "video game",
    "dvd-rom",
    "dvd rom",
    "dvd",
    "2k games",
    "electronic arts",
    "firefly studios",
    "warner bros multiplayer",
    "ea / dice",
    "ea dice",
    "ntsc-u/c",
    "ntsc u c",
    "action & adventure",
    "action adventure",
    "us version",
    "us edition",
    "game esrb",
    "esrb",
    "promo",
    "read a10",
    "slipping",
]

NOISE_WORDS = {
    "brand",
    "factory",
    "fast",
    "free",
    "read",
    "sealed",
    "shipping",
    "ships",
    "microsoft",
    "sony",
}

TRIM_NOISE_WORDS = NOISE_WORDS


def catalog_discovery_title(title: str | None) -> str:
    """Remove a standalone catalog package annotation, not a named bundle.

    Discovery still runs the shared search cleaner; full raw titles remain
    authoritative for edition, package contents and physical-condition checks.
    FIFA/NHL Bundle, Starter Pack, hardware bundles and subtitles stay intact.
    """
    return re.sub(r"\(\s*bundle\s*\)", " ", str(title or ""), flags=re.I)


def clean_marketplace_title_for_search(title: str | None) -> str:
    """Clean an eBay/marketplace title for Amazon catalog search.

    This keeps useful title and platform terms, removes common condition/shipping
    noise, drops release years inside system parentheticals, and moves leading
    system terms to the end of the query.
    """
    cleaned_title, leading_systems = decompose_title_for_search(title)
    search_term = cleanup_search_text(
        " ".join([cleaned_title, " ".join(leading_systems)])
    )

    return search_term


def decompose_title_for_search(
    title: str | None,
    *,
    leading_system_aliases: list[str] | None = None,
    remove_marketplace_noise: bool = True,
    remove_platform_parentheticals: bool = False,
) -> tuple[str, list[str]]:
    """Return a cleaned core title and any leading platform terms.

    The default path is the existing marketplace/eBay behavior. Supplier feeds
    can reuse the same punctuation and leading-platform decomposition while
    retaining edition, region, bundle, accessory, and other identity evidence.
    """
    if not title:
        return "", []
    if remove_marketplace_noise and re.search(r"\bwii\s+play\b", title, flags=re.IGNORECASE):
        return "Wii Play", []

    value = remove_parenthetical_release_years(title) if remove_marketplace_noise else title
    if remove_platform_parentheticals:
        value = strip_platform_only_parentheticals(value, leading_system_aliases or LEADING_SYSTEM_ALIASES)
    value = apply_special_cases(value)
    if remove_marketplace_noise:
        value = remove_noise_words(trim_noise_words(remove_noise_phrases(value)))
    return move_leading_system_terms(value, aliases=leading_system_aliases)


def strip_platform_only_parentheticals(value: str, aliases: list[str]) -> str:
    """Remove a parenthetical only when every segment is a platform alias."""
    normalized_aliases = {cleanup_search_text(alias).casefold() for alias in aliases}

    def replace(match: re.Match[str]) -> str:
        segments = [cleanup_search_text(part).casefold() for part in re.split(r"[/,|]", match.group(1))]
        return " " if segments and all(segment in normalized_aliases for segment in segments) else match.group(0)

    return re.sub(r"\(([^()]*)\)", replace, value)


def apply_special_cases(value: str) -> str:
    current_value = value

    if re.search(r"\bwii\s+play\b", current_value, flags=re.IGNORECASE):
        current_value = re.sub(
            r"\bwii\s+play\b",
            "Wii Play",
            current_value,
            flags=re.IGNORECASE,
        )

    return current_value


def remove_noise_phrases(value: str) -> str:
    current_value = value

    for phrase in sorted(NOISE_PHRASES, key=len, reverse=True):
        current_value = re.sub(
            rf"(^|\b){re.escape(phrase)}(?=\s|\b|$)",
            " ",
            current_value,
            flags=re.IGNORECASE,
        )

    return current_value


def remove_parenthetical_release_years(value: str) -> str:
    def replace_match(match):
        contents = match.group(1)
        cleaned_contents = cleanup_search_text(
            re.sub(r"\b(?:19|20)\d{2}\b", " ", contents)
        )

        return f" {cleaned_contents} " if cleaned_contents else " "

    return re.sub(r"\(([^)]*)\)", replace_match, value)


def trim_noise_words(value: str) -> str:
    words = cleanup_search_text(value).split(" ")

    while words and words[0].lower() in TRIM_NOISE_WORDS:
        words.pop(0)

    while words and words[-1].lower() in TRIM_NOISE_WORDS:
        words.pop()

    return " ".join(words)


def remove_noise_words(value: str) -> str:
    words = [
        word
        for word in cleanup_search_text(value).split(" ")
        if word.lower() not in NOISE_WORDS
    ]

    return " ".join(words)


def move_leading_system_terms(value: str, *, aliases: list[str] | None = None) -> tuple[str, list[str]]:
    leading_systems = []
    remaining_title = cleanup_search_text(value)
    matched = True

    while matched:
        matched = False

        for alias in aliases or LEADING_SYSTEM_ALIASES:
            match = re.match(
                rf"^{re.escape(alias)}(?=\s|[-:/|]|$)",
                remaining_title,
                flags=re.IGNORECASE,
            )

            if not match:
                continue

            leading_systems.append(match.group(0))
            remaining_title = cleanup_search_text(
                re.sub(r"^[-:/|\s]+", "", remaining_title[match.end():])
            )
            matched = True
            break

    return remaining_title, leading_systems


def move_trailing_system_terms(value: str, *, aliases: list[str] | None = None) -> tuple[str, list[str]]:
    trailing_systems = []
    remaining_title = cleanup_search_text(value)
    for alias in aliases or LEADING_SYSTEM_ALIASES:
        match = re.search(rf"\s+{re.escape(alias)}$", remaining_title, flags=re.IGNORECASE)
        if match:
            trailing_systems.append(alias)
            remaining_title = remaining_title[:match.start()]
            break
    return cleanup_search_text(remaining_title), trailing_systems


def cleanup_search_text(value: str) -> str:
    text = re.sub(r"[()[\]{}\"]", " ", value or "")
    text = re.sub(r"[.,!?*]+", " ", text)
    text = re.sub(r"\s*[/|]\s*", " ", text)
    text = re.sub(r"\s*[-:\u2013\u2014\u2022]\s*", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()
