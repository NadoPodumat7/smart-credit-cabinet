"""Проверки реквизитов: ИНН, ОГРН, ОГРНИП. Владелец — капитан.

Копия на TypeScript — frontend/src/validators.ts, алгоритм и коды ошибок те же.
Функции *_error возвращают код из FieldErrorCode (backend/openapi.yaml) или None, если всё верно;
тексты ошибок — copy/ru.json → errors.{code}.

Алгоритмы контрольных сумм ФНС:
- ИНН юрлица (10 цифр): одна контрольная цифра, веса 2, 4, 10, 3, 5, 9, 4, 6, 8;
- ИНН ИП (12 цифр): две контрольные цифры;
- ОГРН (13 цифр): первые 12 цифр mod 11, затем mod 10;
- ОГРНИП (15 цифр): первые 14 цифр mod 13, затем mod 10.
"""

from typing import Literal

INN_LLC_WEIGHTS = (2, 4, 10, 3, 5, 9, 4, 6, 8)
INN_IE_WEIGHTS_11 = (7, 2, 4, 10, 3, 5, 9, 4, 6, 8)
INN_IE_WEIGHTS_12 = (3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8)

EntityType = Literal["LLC", "IE"]


def _check_digit(digits: str, weights: tuple[int, ...]) -> int:
    return sum(int(d) * w for d, w in zip(digits, weights, strict=True)) % 11 % 10


def _is_digits(value: str, *lengths: int) -> bool:
    return value.isascii() and value.isdigit() and len(value) in lengths


def is_valid_inn(value: str) -> bool:
    """ИНН юрлица (10 цифр) или ИП (12 цифр) с верными контрольными цифрами."""
    if _is_digits(value, 10):
        return _check_digit(value[:9], INN_LLC_WEIGHTS) == int(value[9])
    if _is_digits(value, 12):
        return _check_digit(value[:10], INN_IE_WEIGHTS_11) == int(value[10]) and _check_digit(
            value[:11], INN_IE_WEIGHTS_12
        ) == int(value[11])
    return False


def is_valid_ogrn(value: str) -> bool:
    """ОГРН юрлица: 13 цифр."""
    return _is_digits(value, 13) and int(value[:12]) % 11 % 10 == int(value[12])


def is_valid_ogrnip(value: str) -> bool:
    """ОГРНИП индивидуального предпринимателя: 15 цифр."""
    return _is_digits(value, 15) and int(value[:14]) % 13 % 10 == int(value[14])


def entity_type_by_inn(value: str) -> EntityType | None:
    """Тип по длине ИНН: 10 цифр — юрлицо, 12 — ИП. Контрольные суммы не проверяет."""
    if _is_digits(value, 10):
        return "LLC"
    if _is_digits(value, 12):
        return "IE"
    return None


def inn_error(value: str) -> str | None:
    """REQUIRED, INVALID_FORMAT, INN_CHECKSUM или None."""
    if not value:
        return "REQUIRED"
    if entity_type_by_inn(value) is None:
        return "INVALID_FORMAT"
    return None if is_valid_inn(value) else "INN_CHECKSUM"


def ogrn_error(value: str) -> str | None:
    """ОГРН (13 цифр) или ОГРНИП (15 цифр): REQUIRED, INVALID_FORMAT, OGRN_CHECKSUM или None."""
    if not value:
        return "REQUIRED"
    if _is_digits(value, 13):
        return None if is_valid_ogrn(value) else "OGRN_CHECKSUM"
    if _is_digits(value, 15):
        return None if is_valid_ogrnip(value) else "OGRN_CHECKSUM"
    return "INVALID_FORMAT"
