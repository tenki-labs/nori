"""Tests for the v2.2 anglicism detector (scripts/anglicisms.py)."""
from anglicisms import count, merge, score


def test_native_sentence_has_no_hits():
    c = count("Fristen for å søke er fredag klokka tolv, og søknaden sendes til kommunen.")
    assert c.total == 0


def test_loanword_inflected():
    c = count("Deadlinen er fredag, og vi venter på feedbacken fra styret.")
    assert c.loan == 2


def test_calque_when_it_comes_to():
    c = count("Når det kommer til økonomien, er situasjonen stabil.")
    assert c.calque >= 1


def test_apostrophe_genitive_is_orthography():
    c = count("Ola's bil står parkert utenfor.")
    assert c.ortho >= 1
    assert count("Olas bil står parkert utenfor.").ortho == 0


def test_english_subordinate_word_order():
    c = count("Jeg vet at han kommer ikke i kveld.")
    assert c.order == 1
    assert count("Jeg vet at han ikke kommer i kveld.").order == 0


def test_score_is_one_at_or_below_native_and_halves_at_tolerance():
    native = count("Fristen er fredag. " * 50)
    assert score(native, native) == 1.0
    model = merge([count("Deadlinen er fredag. " * 10), count("ord " * 970)])
    # 30 + 970 = 1,000 words with 10 loanwords = 10 per 1k above native 0 -> 1 / (1 + 10)
    assert abs(score(model, native) - 1 / 11) < 1e-9


def test_norwegian_homograph_skiller_is_not_a_loan():
    assert count("Det som skiller dem, er prisen.").loan == 0
    assert count("Han mangler skillsene som trengs.").loan == 1
