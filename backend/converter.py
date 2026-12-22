from backend.runes_data import (
    BACK_VOWELS,
    FOREIGN_KAZAKH_CHARS,
    FRONT_VOWELS,
    KAZAKH_TO_LATIN,
    LIGATURES,
    OLD_TURKIC_ALIASES,
    OLD_TURKIC_DICT,
    PAIRS,
    PUNCT_RE,
    RUNE_DIVIDER,
    SINGLES,
    VOWELS,
)


def clean_words(text: str) -> list[str]:
    no_punct = PUNCT_RE.sub(" ", text.lower())
    return [w for w in no_punct.split() if w]


def _detect_front_vowel(chars: list[str]) -> bool:
    has_front = any(c in FRONT_VOWELS for c in chars)
    has_back = any(c in BACK_VOWELS for c in chars)
    return has_front and not has_back


def _vowel_positions(chars: list[str]) -> list[int]:
    return [i for i, c in enumerate(chars) if c in VOWELS]


def _should_drop_vowel(chars: list[str], pos: int, vowel_indices: list[int]) -> bool:
    ch = chars[pos]
    is_last = pos == len(chars) - 1
    is_first_vowel = bool(vowel_indices) and pos == vowel_indices[0]

    if ch in ("a", "ä"):
        return not is_last
    if not is_last and not is_first_vowel:
        return True
    return False


def translit_word(word: str) -> dict:
    foreign = sorted({ch for ch in word if ch in FOREIGN_KAZAKH_CHARS})
    if foreign:
        return {
            "word": word,
            "status": "rejected",
            "reason": f"чужие звуки: {', '.join(foreign)}",
            "runes": "",
        }

    lat_chars = []
    for ch in word:
        if ch in KAZAKH_TO_LATIN:
            mapped = KAZAKH_TO_LATIN[ch]
            if mapped:
                lat_chars.append(mapped)
        else:
            lat_chars.append(ch)

    is_front = _detect_front_vowel(lat_chars)
    pair_idx = 1 if is_front else 0
    vowel_indices = _vowel_positions(lat_chars)

    out = []
    i = 0
    while i < len(lat_chars):
        bigram = "".join(lat_chars[i : i + 2])
        if bigram in LIGATURES:
            out.append(LIGATURES[bigram])
            i += 2
            continue

        ch = lat_chars[i]
        if ch in VOWELS:
            if not _should_drop_vowel(lat_chars, i, vowel_indices):
                out.append(VOWELS[ch])
            i += 1
            continue

        if ch in PAIRS:
            out.append(PAIRS[ch][pair_idx])
        elif ch in SINGLES:
            out.append(SINGLES[ch])
        else:
            out.append(ch)
        i += 1

    return {
        "word": word,
        "status": "ok",
        "reason": "",
        "runes": "".join(out),
    }


def old_turkic_word(word: str) -> dict:
    key = OLD_TURKIC_ALIASES.get(word, word)
    runes = OLD_TURKIC_DICT.get(key)
    if runes is None:
        return {
            "word": word,
            "status": "missing",
            "reason": "нет в словаре",
            "runes": "",
        }
    return {
        "word": word,
        "status": "ok",
        "reason": key,
        "runes": runes,
    }


def convert_text(text: str, mode: str = "translit") -> dict:
    words = clean_words(text)
    items = [
        old_turkic_word(w) if mode == "old_turkic" else translit_word(w)
        for w in words
    ]
    ok_runes = [item["runes"] for item in items if item["status"] == "ok"]
    rtl_line = RUNE_DIVIDER.join(reversed(ok_runes))

    return {
        "mode": mode,
        "items": items,
        "words": words,
        "runeWords": [item["runes"] or f"[{item['reason']}]" for item in items],
        "rtlLine": rtl_line,
    }