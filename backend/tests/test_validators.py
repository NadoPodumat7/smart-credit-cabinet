"""Проверки ИНН, ОГРН и ОГРНИП из shared/validators.py. Реквизиты персон читаем из data/personas.yaml."""

import pytest

from app import seed
from shared.validators import (
    entity_type_by_inn,
    inn_error,
    is_valid_inn,
    is_valid_ogrn,
    is_valid_ogrnip,
    ogrn_error,
)

PERSONAS = seed.load_personas(seed.personas_path())


def ogrn_of(persona: dict) -> str:
    egrul = persona["egrul"]
    return egrul["ogrn"] if egrul["type"] == "LLC" else egrul["ogrnip"]


def break_digit(value: str, index: int) -> str:
    """Та же строка с другой цифрой на позиции index — контрольная сумма перестаёт сходиться."""
    return value[:index] + str((int(value[index]) + 1) % 10) + value[index + 1 :]


@pytest.mark.parametrize("persona", PERSONAS, ids=lambda p: p["id"])
def test_persona_requisites_are_valid(persona: dict) -> None:
    inn = persona["inn"]
    assert is_valid_inn(inn)
    assert inn_error(inn) is None
    assert entity_type_by_inn(inn) == persona["egrul"]["type"]
    assert ogrn_error(ogrn_of(persona)) is None


@pytest.mark.parametrize("persona", PERSONAS, ids=lambda p: p["id"])
def test_wrong_check_digit_is_caught(persona: dict) -> None:
    inn = persona["inn"]
    assert inn_error(break_digit(inn, len(inn) - 1)) == "INN_CHECKSUM"
    if len(inn) == 12:
        # у ИП две контрольные цифры: ломаем первую, вторую не трогаем
        assert inn_error(break_digit(inn, 10)) == "INN_CHECKSUM"
    ogrn = ogrn_of(persona)
    assert ogrn_error(break_digit(ogrn, len(ogrn) - 1)) == "OGRN_CHECKSUM"


@pytest.mark.parametrize(
    ("value", "code"),
    [
        ("", "REQUIRED"),
        ("7743158810", "INN_CHECKSUM"),  # TS-07.1
        ("77431588", "INVALID_FORMAT"),
        ("77431588191", "INVALID_FORMAT"),
        ("774315881a", "INVALID_FORMAT"),
        (" 7743158819", "INVALID_FORMAT"),
        ("７７４３１５８８１９", "INVALID_FORMAT"),  # полноширинные цифры
    ],
)
def test_inn_errors(value: str, code: str) -> None:
    assert inn_error(value) == code
    assert not is_valid_inn(value)


@pytest.mark.parametrize(
    ("value", "code"),
    [
        ("", "REQUIRED"),
        ("122773998698", "INVALID_FORMAT"),
        ("12277399869801", "INVALID_FORMAT"),
        ("122773998698X", "INVALID_FORMAT"),
    ],
)
def test_ogrn_errors(value: str, code: str) -> None:
    assert ogrn_error(value) == code
    assert not is_valid_ogrn(value)
    assert not is_valid_ogrnip(value)
