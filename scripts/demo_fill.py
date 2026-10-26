"""Демо-заявки для репетиции и показа: по одной на персону, кроме client.green.

    python3 scripts/demo_fill.py [API_URL]      # по умолчанию http://localhost:8000
    make demo-fill                              # локально
    make stand-reset HOST=root@<IP>             # стенд: сброс БД и это наполнение

Заявки подаются через тот же API, что у фронта, и проходят настоящий конвейер:
  client.yellow — контрпредложение (COUNTER_OFFER), оферты действуют offer_ttl_days (5 дней);
  client.info   — дозапрос выписки (INFO_REQUESTED), ждёт ответа клиента;
  client.manual — ручная проверка (MANUAL_REVIEW), свободна в очереди андеррайтера;
  client.red    — отказ по стоп-фактору (REJECTED).
client.green остаётся без заявок — для живой подачи TS-01.
Анкеты — те же, что в Bruno-коллекции (docs/collection, TS-02…TS-05). Только stdlib: запускается без venv.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request

PASSWORD = os.getenv("DEMO_PASSWORD", "demo")
TIMEOUT_SECONDS = 300  # со STAND_LLM=on воркеры ждут ответа модели до 75 с
CONSENTS = {"bki": {"given": True}, "pd": {"given": True}}

DEMO = [
    (
        "client.yellow",
        "COUNTER_OFFER",
        {
            "product_code": "EXPRESS",
            "amount_rub": 2500000,
            "term_months": 24,
            "purpose": "Ремонт и оборудование кухни",
            "goal": "equipment",
            "declared_monthly_revenue_rub": 950000,
            "current_loans_payment_rub": 250000,
        },
    ),
    (
        "client.info",
        "INFO_REQUESTED",
        {
            "product_code": "EXPRESS",
            "amount_rub": 2000000,
            "term_months": 24,
            "purpose": "Закупка материалов под контракт",
            "goal": "working",
            "declared_monthly_revenue_rub": 2000000,
            "current_loans_payment_rub": 80000,
        },
    ),
    (
        "client.manual",
        "MANUAL_REVIEW",
        {
            "product_code": "DEVELOPMENT",
            "amount_rub": 25000000,
            "term_months": 60,
            "purpose": "Покупка 5 грузовых автомобилей",
            "goal": "equipment",
            "declared_monthly_revenue_rub": 12500000,
            "current_loans_payment_rub": 1200000,
            "collateral": {"type": "VEHICLES", "value_rub": 32000000},
        },
    ),
    (
        "client.red",
        "REJECTED",
        {
            "product_code": "EXPRESS",
            "amount_rub": 5000000,
            "term_months": 36,
            "purpose": "Пополнение оборотных средств",
            "goal": "working",
            "declared_monthly_revenue_rub": 2500000,
            "current_loans_payment_rub": 600000,
        },
    ),
]


def call(api: str, method: str, path: str, body: dict | None = None, token: str | None = None) -> dict | list:
    data = json.dumps(body).encode() if body else None
    request = urllib.request.Request(api + path, method=method, data=data)  # noqa: S310 — схема проверена в main
    request.add_header("Content-Type", "application/json")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
            return json.load(response)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:300]
        raise SystemExit(f"{method} {path}: HTTP {exc.code} {detail}") from exc


def fill(api: str) -> None:
    submitted = []
    for login, expected, form in DEMO:
        token = call(api, "POST", "/auth/login", {"login": login, "password": PASSWORD})["access_token"]
        existing = call(api, "GET", "/applications", token=token)
        if existing:
            print(f"{login}: заявки уже есть ({len(existing)}), пропускаю — чистый стенд: make stand-reset")
            continue
        app = call(api, "POST", "/applications", {**form, "consents": CONSENTS}, token)
        app = call(api, "POST", f"/applications/{app['id']}/submit", {"version": app["version"]}, token)
        submitted.append((login, expected, token, app))
        print(f"{login}: подана {app['number']}, ждём {expected}")

    deadline = time.monotonic() + TIMEOUT_SECONDS
    failed = False
    for login, expected, token, app in submitted:
        while True:
            status = call(api, "GET", f"/applications/{app['id']}", token=token)["status"]
            if status == expected:
                print(f"{login}: {app['number']} → {status}")
                break
            if time.monotonic() > deadline:
                print(f"{login}: {app['number']} осталась в {status}, ожидался {expected}", file=sys.stderr)
                failed = True
                break
            time.sleep(1)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    api_url = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000").rstrip("/")
    if not api_url.startswith(("http://", "https://")):
        raise SystemExit(f"API_URL должен начинаться с http:// или https://: {api_url!r}")
    fill(api_url)
