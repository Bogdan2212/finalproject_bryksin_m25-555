import hashlib
import secrets
from datetime import datetime
from typing import Dict, Optional

from .exceptions import InsufficientFundsError


class User:
    def __init__(
        self,
        user_id: int,
        username: str,
        password: str,
        registration_date: Optional[datetime] = None,
    ):
        self._user_id = user_id
        self._username = self._validate_username(username)
        self._salt = secrets.token_hex(8)
        self._hashed_password = self._hash_password(password)
        self._registration_date = registration_date or datetime.now()

    def _validate_username(self, username: str) -> str:
        if not username or not username.strip():
            raise ValueError("Имя пользователя не может быть пустым")
        return username.strip()

    def _validate_password(self, password: str) -> str:
        if len(password) < 4:
            raise ValueError("Пароль должен быть не короче 4 символов")
        return password

    def _hash_password(self, password: str) -> str:
        validated_password = self._validate_password(password)
        return hashlib.sha256(
            f"{validated_password}{self._salt}".encode()
        ).hexdigest()

    def get_user_info(self) -> Dict:
        return {
            "user_id": self._user_id,
            "username": self._username,
            "registration_date": self._registration_date.isoformat(),
        }

    def change_password(self, new_password: str) -> None:
        self._hashed_password = self._hash_password(new_password)

    def verify_password(self, password: str) -> bool:
        return self._hashed_password == hashlib.sha256(
            f"{password}{self._salt}".encode()
        ).hexdigest()

    @property
    def user_id(self) -> int:
        return self._user_id

    @property
    def username(self) -> str:
        return self._username

    @username.setter
    def username(self, value: str) -> None:
        self._username = self._validate_username(value)

    @property
    def registration_date(self) -> datetime:
        return self._registration_date


class Wallet:
    def __init__(self, currency_code: str, balance: float = 0.0):
        self.currency_code = currency_code.upper()
        self._balance = self._validate_balance(balance)

    def _validate_balance(self, balance: float) -> float:
        if not isinstance(balance, (int, float)):
            raise ValueError("Баланс должен быть числом")
        if balance < 0:
            raise ValueError("Баланс не может быть отрицательным")
        return float(balance)

    def deposit(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("Сумма пополнения должна быть положительной")
        self._balance += amount

    def withdraw(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("Сумма снятия должна быть положительной")
        if amount > self._balance:
            raise InsufficientFundsError(
                available=self._balance,
                required=amount,
                code=self.currency_code
            )
        self._balance -= amount

    def get_balance_info(self) -> Dict:
        return {
            "currency_code": self.currency_code,
            "balance": self._balance,
        }

    @property
    def balance(self) -> float:
        return self._balance

    @balance.setter
    def balance(self, value: float) -> None:
        self._balance = self._validate_balance(value)


class Portfolio:
    def __init__(self, user_id: int):
        self._user_id = user_id
        self._wallets: Dict[str, Wallet] = {}

    def add_currency(self, currency_code: str) -> None:
        code = currency_code.upper()
        if code in self._wallets:
            raise ValueError(f"Валюта {code} уже есть в портфеле")
        self._wallets[code] = Wallet(code)

    def get_wallet(self, currency_code: str) -> Optional[Wallet]:
        return self._wallets.get(currency_code.upper())

    def get_total_value(self, base_currency: str = "USD") -> float:
        from .utils import get_exchange_rate

        total_value = 0.0

        for wallet in self._wallets.values():
            if wallet.currency_code == base_currency:
                total_value += wallet.balance
            else:
                rate = get_exchange_rate(wallet.currency_code, base_currency)
                if rate:
                    total_value += wallet.balance * rate

        return total_value

    @property
    def user_id(self) -> int:
        return self._user_id

    @property
    def wallets(self) -> Dict[str, Wallet]:
        return self._wallets.copy()