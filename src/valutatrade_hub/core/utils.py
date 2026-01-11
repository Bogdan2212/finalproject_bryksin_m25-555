import json
import os
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, Tuple

from .currencies import get_currency
from .exceptions import ApiRequestError, CurrencyNotFoundError
from .settings import SettingsLoader

EXCHANGE_RATES = {
    "EUR_USD": 1.0786,
    "BTC_USD": 59337.21,
    "RUB_USD": 0.01016,
    "ETH_USD": 3720.00,
    "USD_EUR": 0.9271,
    "USD_BTC": 0.00001685,
    "USD_RUB": 98.4252,
    "USD_ETH": 0.0002688,
}


def load_data(filepath: str) -> Dict[str, Any]:
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def save_data(filepath: str, data: Dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_exchange_rate(from_currency: str, to_currency: str) -> Optional[float]:
    if from_currency == to_currency:
        return 1.0

    rate_key = f"{from_currency}_{to_currency}"
    return EXCHANGE_RATES.get(rate_key)


def load_rates() -> Dict[str, Any]:
    settings = SettingsLoader()
    data_dir = settings.get("data_directory", "data")
    return load_data(f"{data_dir}/rates.json")


def save_rates(rates_data: Dict[str, Any]) -> None:
    settings = SettingsLoader()
    data_dir = settings.get("data_directory", "data")
    save_data(f"{data_dir}/rates.json", rates_data)


def load_users() -> Dict[str, Any]:
    settings = SettingsLoader()
    data_dir = settings.get("data_directory", "data")
    return load_data(f"{data_dir}/users.json")


def save_users(users_data: Dict[str, Any]) -> None:
    settings = SettingsLoader()
    data_dir = settings.get("data_directory", "data")
    save_data(f"{data_dir}/users.json", users_data)


def load_portfolios() -> Dict[str, Any]:
    settings = SettingsLoader()
    data_dir = settings.get("data_directory", "data")
    return load_data(f"{data_dir}/portfolios.json")


def save_portfolios(portfolios_data: Dict[str, Any]) -> None:
    settings = SettingsLoader()
    data_dir = settings.get("data_directory", "data")
    save_data(f"{data_dir}/portfolios.json", portfolios_data)


def is_rate_fresh(updated_at: str) -> bool:
    try:
        settings = SettingsLoader()
        ttl_seconds = settings.get("rates_ttl_seconds", 300)

        updated_time = datetime.fromisoformat(updated_at)
        return datetime.now() - updated_time < timedelta(seconds=ttl_seconds)
    except (ValueError, TypeError):
        return False


def validate_currency_code(code: str) -> None:
    try:
        get_currency(code)
    except CurrencyNotFoundError:
        raise CurrencyNotFoundError(code)


def get_fresh_rate(from_currency: str, to_currency: str) -> Tuple[float, str]:
    validate_currency_code(from_currency)
    validate_currency_code(to_currency)

    rates_data = load_rates()
    rate_key = f"{from_currency}_{to_currency}"

    if rate_key in rates_data and is_rate_fresh(
        rates_data[rate_key].get("updated_at", "")
    ):
        rate_data = rates_data[rate_key]
        return rate_data["rate"], rate_data["updated_at"]

    rate = get_exchange_rate(from_currency, to_currency)
    if not rate:
        raise ApiRequestError("Сервис курсов недоступен")

    updated_at = datetime.now().isoformat()
    rates_data[rate_key] = {"rate": rate, "updated_at": updated_at}
    save_rates(rates_data)

    return rate, updated_at