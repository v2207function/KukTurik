from backend.dts_words import DTS_KZ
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


def _rune_codes(runes: str) -> str:
    if not runes:
        return "—"
    return " ".join(f"U+{ord(ch):04X}" for ch in runes)


def _build_translit_breakdown(word: str) -> list[dict]:
    lat_chars: list[tuple[str, str]] = []
    rows: list[dict] = []

    for ch in word:
        if ch in FOREIGN_KAZAKH_CHARS:
            rows.append({
                "source": ch,
                "harmony": "чужой звук",
                "rune": "",
                "codes": "—",
                "note": "отклонено в режиме транслитерации",
            })
            continue

        mapped = KAZAKH_TO_LATIN.get(ch, ch)
        if mapped == "":
            rows.append({
                "source": ch,
                "harmony": "немой знак",
                "rune": "",
                "codes": "—",
                "note": "опущен",
            })
            continue

        lat_chars.append((ch, mapped))

    lat_only = [m for _, m in lat_chars]
    is_front = _detect_front_vowel(lat_only)
    harmony_label = "жіңішке" if is_front else "жуан"
    pair_idx = 1 if is_front else 0
    vowel_indices = [i for i, c in enumerate(lat_only) if c in VOWELS]

    i = 0
    while i < len(lat_chars):
        src_ch, lat_ch = lat_chars[i]
        bigram = "".join(lat_only[i : i + 2])

        if bigram in LIGATURES and i + 1 < len(lat_chars):
            src_next, _ = lat_chars[i + 1]
            rune = LIGATURES[bigram]
            rows.append({
                "source": f"{src_ch}{src_next} ({bigram})",
                "harmony": "лигатура",
                "rune": rune,
                "codes": _rune_codes(rune),
                "note": "сочетание",
            })
            i += 2
            continue

        if lat_ch in VOWELS:
            dropped = _should_drop_vowel(lat_only, i, vowel_indices)
            rune = "" if dropped else VOWELS[lat_ch]
            rows.append({
                "source": f"{src_ch} ({lat_ch})",
                "harmony": harmony_label,
                "rune": rune,
                "codes": _rune_codes(rune),
                "note": "опущена по правилу" if dropped else "гласная",
            })
            i += 1
            continue

        if lat_ch in PAIRS:
            rune = PAIRS[lat_ch][pair_idx]
            rows.append({
                "source": f"{src_ch} ({lat_ch})",
                "harmony": harmony_label,
                "rune": rune,
                "codes": _rune_codes(rune),
                "note": "парная согласная",
            })
        elif lat_ch in SINGLES:
            rune = SINGLES[lat_ch]
            rows.append({
                "source": f"{src_ch} ({lat_ch})",
                "harmony": "одиночная",
                "rune": rune,
                "codes": _rune_codes(rune),
                "note": "одиночная согласная",
            })
        else:
            rows.append({
                "source": src_ch,
                "harmony": "прочее",
                "rune": lat_ch,
                "codes": _rune_codes(lat_ch),
                "note": "без замены",
            })
        i += 1

    return rows


def translit_word(word: str) -> dict:
    breakdown = _build_translit_breakdown(word)
    foreign = sorted({ch for ch in word if ch in FOREIGN_KAZAKH_CHARS})
    if foreign:
        return {
            "word": word,
            "status": "rejected",
            "reason": f"чужие звуки: {', '.join(foreign)}",
            "runes": "",
            "breakdown": breakdown,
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
        "breakdown": breakdown,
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
            "breakdown": [],
        }

    breakdown = [
        {
            "source": f"ключ: {key}",
            "harmony": "словарь",
            "rune": ch,
            "codes": f"U+{ord(ch):04X}",
            "note": "из словаря древнетюркского",
        }
        for ch in runes
    ]

    return {
        "word": word,
        "status": "ok",
        "reason": f"{key}, {DTS_KZ[key]}" if key in DTS_KZ else key,
        "runes": runes,
        "breakdown": breakdown,
    }


def convert_text(text: str, mode: str = "translit") -> dict:
    words = clean_words(text)
    items = [
        old_turkic_word(w) if mode == "old_turkic" else translit_word(w)
        for w in words
    ]
    ok_runes = [item["runes"] for item in items if item["status"] == "ok"]
    rtl_line = RUNE_DIVIDER.join(ok_runes)

    return {
        "mode": mode,
        "items": items,
        "words": words,
        "runeWords": [item["runes"] or f"[{item['reason']}]" for item in items],
        "rtlLine": rtl_line,
    }