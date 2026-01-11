from abc import ABC, abstractmethod
from typing import Dict


class CurrencyNotFoundError(Exception):
    pass


class Currency(ABC):
    def __init__(self, name: str, code: str):
        self._validate_code(code)
        self._validate_name(name)
        self._name = name
        self._code = code.upper()

    def _validate_code(self, code: str) -> None:
        if not (2 <= len(code) <= 5):
            msg = "Код валюты должен быть от 2 до 5 символов"
            raise ValueError(msg)
        if not code.isalnum():
            msg = "Код валюты должен содержать только буквы и цифры"
            raise ValueError(msg)

    def _validate_name(self, name: str) -> None:
        if not name or not name.strip():
            raise ValueError("Название валюты не может быть пустым")

    @abstractmethod
    def get_display_info(self) -> str:
        pass

    @property
    def name(self) -> str:
        return self._name

    @property
    def code(self) -> str:
        return self._code


class FiatCurrency(Currency):
    def __init__(self, name: str, code: str, issuing_country: str):
        super().__init__(name, code)
        self._issuing_country = issuing_country

    def get_display_info(self) -> str:
        return f"[FIAT] {self._code} — {self._name} (Issuing: {self._issuing_country})"

    @property
    def issuing_country(self) -> str:
        return self._issuing_country


class CryptoCurrency(Currency):
    def __init__(self, name: str, code: str, algorithm: str, market_cap: float = 0.0):
        super().__init__(name, code)
        self._algorithm = algorithm
        self._market_cap = market_cap

    def get_display_info(self) -> str:
        mcap_str = (
            f"{self._market_cap:.2e}"
            if self._market_cap > 1e9
            else str(self._market_cap)
        )
        info = f"[CRYPTO] {self._code} — {self._name}"
        info += f" (Algo: {self._algorithm}, MCAP: {mcap_str})"
        return info

    @property
    def algorithm(self) -> str:
        return self._algorithm

    @property
    def market_cap(self) -> float:
        return self._market_cap


_currency_registry: Dict[str, Currency] = {}


def _initialize_currencies() -> None:
    fiats = [
        FiatCurrency("US Dollar", "USD", "United States"),
        FiatCurrency("Euro", "EUR", "Eurozone"),
        FiatCurrency("Russian Ruble", "RUB", "Russia"),
    ]

    cryptos = [
        CryptoCurrency("Bitcoin", "BTC", "SHA-256", 1.12e12),
        CryptoCurrency("Ethereum", "ETH", "Ethash", 4.5e11),
    ]

    for currency in fiats + cryptos:
        _currency_registry[currency.code] = currency


def get_currency(code: str) -> Currency:
    if not _currency_registry:
        _initialize_currencies()

    currency = _currency_registry.get(code.upper())
    if not currency:
        raise CurrencyNotFoundError(f"Неизвестная валюта '{code}'")
    return currency


def get_all_currencies() -> Dict[str, Currency]:
    if not _currency_registry:
        _initialize_currencies()
    return _currency_registry.copy()