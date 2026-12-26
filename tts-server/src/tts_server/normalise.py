"""Numbers -> Malayalam words, applied to text before TTS.

Written forms: tens and hundreds join their remainder with sandhi in one word
(ഇരുപത്തിയഞ്ച്, നൂറ്റിയൊന്ന്, നൂറ്റമ്പത്). Larger groups are separate words
(ആയിരത്തി നൂറ്റമ്പത്, രണ്ട് ലക്ഷം). Values above 9,999,999 and numbers with leading
zeros are read digit by digit.
"""

import re

from tts_server import number_words as w

MAX_SPELLED = 9_999_999

_DIGIT_MAP = str.maketrans(w.MALAYALAM_DIGITS, "0123456789")
_CURRENCY = "|".join(re.escape(p) for p in w.CURRENCY_PREFIXES)
_NUMBER = re.compile(
    rf"(?P<cur>(?:{_CURRENCY})\s*)?(?<!\w)(?P<int>\d+(?:,\d{{2,3}})*)(?:\.(?P<frac>\d+))?"
)


def _stem(word: str) -> str:
    """Joining form of a number word (ഇരുപത് -> ഇരുപത്തി, ആയിരം -> ആയിരത്തി)."""
    if word.endswith("ം"):
        return word[:-1] + "ത്തി"
    if word.endswith("റ്"):
        return word + "റി"
    return word + "തി"


def _join(stem: str, word: str) -> str:
    first = word[0]
    if first not in w.VOWEL_SIGNS:
        return stem + word
    sign = w.VOWEL_SIGNS[first]
    if word in w.ELIDING_WORDS:
        return stem[:-1] + sign + word[1:]
    return stem + "യ" + sign + word[1:]


def _below_100(n: int) -> str:
    if n < 10:
        return w.UNITS[n]
    if n < 20:
        return w.TEENS[n]
    tens, unit = divmod(n, 10)
    if unit == 0:
        return w.TENS[tens]
    return _join(_stem(w.TENS[tens]), w.UNITS[unit])


def _below_1000(n: int) -> str:
    hundreds, rest = divmod(n, 100)
    if hundreds == 0:
        return _below_100(rest)
    if rest == 0:
        return w.HUNDREDS[hundreds]
    return _join(_stem(w.HUNDREDS[hundreds]), _below_100(rest))


def _thousands(n: int, has_rest: bool) -> str:
    if n in w.THOUSANDS:
        word = w.THOUSANDS[n]
    else:
        word = f"{_below_100(n)} {w.THOUSAND}"
    return _stem(word) if has_rest else word


def int_to_words(n: int) -> str:
    """Spell 0..9,999,999 in Malayalam."""
    if not 0 <= n <= MAX_SPELLED:
        raise ValueError("out of range")
    if n == 0:
        return w.ZERO
    lakhs, rest = divmod(n, 100_000)
    thousands, below = divmod(rest, 1000)
    parts: list[str] = []
    if lakhs:
        count = w.ONE_BEFORE_LAKH if lakhs == 1 else _below_100(lakhs)
        lakh = f"{count} {w.LAKH}"
        parts.append(_stem(lakh) if rest else lakh)
    if thousands:
        parts.append(_thousands(thousands, bool(below)))
    if below:
        parts.append(_below_1000(below))
    return " ".join(parts)


def _digits_to_words(digits: str) -> str:
    return " ".join(w.ZERO if d == "0" else w.UNITS[int(d)] for d in digits)


def _integer_words(digits: str) -> str:
    if (len(digits) > 1 and digits[0] == "0") or int(digits) > MAX_SPELLED:
        return _digits_to_words(digits)
    return int_to_words(int(digits))


def _replace(match: re.Match[str]) -> str:
    words = _integer_words(match["int"].replace(",", ""))
    if match["frac"]:
        words += f" {w.DECIMAL_POINT} {_digits_to_words(match['frac'])}"
    if match["cur"]:
        words += f" {w.RUPEE}"
    return words


def normalise(text: str) -> str:
    return _NUMBER.sub(_replace, text.translate(_DIGIT_MAP))
