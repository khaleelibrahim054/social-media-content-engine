import pytest

from tts_server.normalise import int_to_words, normalise

# Documented standard written forms.
INT_CASES = [
    (0, "പൂജ്യം"),
    (1, "ഒന്ന്"),
    (9, "ഒമ്പത്"),
    (10, "പത്ത്"),
    (11, "പതിനൊന്ന്"),
    (19, "പത്തൊമ്പത്"),
    (20, "ഇരുപത്"),
    (21, "ഇരുപത്തിയൊന്ന്"),
    (22, "ഇരുപത്തിരണ്ട്"),
    (25, "ഇരുപത്തിയഞ്ച്"),
    (40, "നാല്പത്"),
    (45, "നാല്പത്തിയഞ്ച്"),
    (99, "തൊണ്ണൂറ്റിയൊമ്പത്"),
    (100, "നൂറ്"),
    (101, "നൂറ്റിയൊന്ന്"),
    (110, "നൂറ്റിപത്ത്"),
    (120, "നൂറ്റിയിരുപത്"),
    (125, "നൂറ്റിയിരുപത്തിയഞ്ച്"),
    (150, "നൂറ്റമ്പത്"),
    (170, "നൂറ്റെഴുപത്"),
    (200, "ഇരുനൂറ്"),
    (250, "ഇരുനൂറ്റമ്പത്"),
    (300, "മുന്നൂറ്"),
    (500, "അഞ്ഞൂറ്"),
    (900, "തൊള്ളായിരം"),
    (999, "തൊള്ളായിരത്തിതൊണ്ണൂറ്റിയൊമ്പത്"),
    (1000, "ആയിരം"),
    (1001, "ആയിരത്തി ഒന്ന്"),
    (1150, "ആയിരത്തി നൂറ്റമ്പത്"),
    (2000, "രണ്ടായിരം"),
    (5000, "അയ്യായിരം"),
    (10000, "പതിനായിരം"),
    (25000, "ഇരുപത്തിയഞ്ച് ആയിരം"),
    (100000, "ഒരു ലക്ഷം"),
    (200000, "രണ്ട് ലക്ഷം"),
    (150000, "ഒരു ലക്ഷത്തി അമ്പത് ആയിരം"),
    (9999999, "തൊണ്ണൂറ്റിയൊമ്പത് ലക്ഷത്തി തൊണ്ണൂറ്റിയൊമ്പത് ആയിരത്തി തൊള്ളായിരത്തിതൊണ്ണൂറ്റിയൊമ്പത്"),
]


@pytest.mark.parametrize(("number", "words"), INT_CASES)
def test_int_to_words(number: int, words: str) -> None:
    assert int_to_words(number) == words


def test_out_of_range() -> None:
    with pytest.raises(ValueError):
        int_to_words(10_000_000)


def test_all_numbers_spell_without_error() -> None:
    for n in range(0, 20000):
        assert int_to_words(n)


def test_ascii_and_malayalam_digits() -> None:
    assert normalise("150 പേർ") == "നൂറ്റമ്പത് പേർ"
    assert normalise("൧൫൦ പേർ") == "നൂറ്റമ്പത് പേർ"


def test_decimal() -> None:
    assert normalise("2.5") == "രണ്ട് പോയിന്റ് അഞ്ച്"
    assert normalise("0.05") == "പൂജ്യം പോയിന്റ് പൂജ്യം അഞ്ച്"


def test_currency() -> None:
    assert normalise("₹500") == "അഞ്ഞൂറ് രൂപ"
    assert normalise("Rs 500") == normalise("Rs.500") == normalise("₹ 500") == "അഞ്ഞൂറ് രൂപ"
    assert normalise("₹2.5") == "രണ്ട് പോയിന്റ് അഞ്ച് രൂപ"


def test_comma_grouping() -> None:
    assert normalise("1,50,000") == "ഒരു ലക്ഷത്തി അമ്പത് ആയിരം"


def test_large_and_leading_zero_read_digitwise() -> None:
    assert normalise("007") == "പൂജ്യം പൂജ്യം ഏഴ്"
    assert normalise("12345678") == " ".join(["ഒന്ന്", "രണ്ട്", "മൂന്ന്", "നാല്", "അഞ്ച്", "ആറ്", "ഏഴ്", "എട്ട്"])


def test_text_without_numbers_untouched() -> None:
    text = "നമസ്കാരം, hello world."
    assert normalise(text) == text
