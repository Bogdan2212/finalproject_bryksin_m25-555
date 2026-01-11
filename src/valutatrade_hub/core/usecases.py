from datetime import datetime
from typing import Any, Dict, Optional, Tuple
from numbers import Number

from .currencies import get_currency
from .decorators import log_action
from .models import Portfolio, User, Wallet
from .utils import (
    get_fresh_rate,
    load_portfolios,
    load_users,
    save_portfolios,
    save_users,
)

class UserManager:
    @staticmethod
    @log_action(verbose=True)
    def register_user(username: str, password: str) -> Tuple[bool, str]:
        try:
            users_data = load_users()
            users = users_data.get("users", [])

            if any(user["username"] == username for user in users):
                return False, f"Имя пользователя '{username}' уже занято"

            user_id = max([user["user_id"] for user in users], default=0) + 1

            user = User(user_id, username, password)
            users.append(
                {
                    "user_id": user.user_id,
                    "username": user.username,
                    "hashed_password": user._hashed_password,
                    "salt": user._salt,
                    "registration_date": user.registration_date.isoformat(),
                }
            )

            users_data["users"] = users
            save_users(users_data)

            portfolio_manager = PortfolioManager()
            portfolio_manager.create_portfolio(user_id)

            return True, f"Пользователь '{username}' зарегистрирован (id={user_id})"

        except Exception as e:
            return False, f"Ошибка регистрации: {e}"

    @staticmethod
    @log_action(verbose=True)
    def login_user(username: str, password: str) -> Tuple[bool, str, Optional[int]]:
        try:
            users_data = load_users()
            users = users_data.get("users", [])

            user_data = next((u for u in users if u["username"] == username), None)
            if not user_data:
                return False, f"Пользователь '{username}' не найден", None

            temp_user = User(
                user_data["user_id"],
                user_data["username"],
                "temp",
                datetime.fromisoformat(user_data["registration_date"]),
            )
            temp_user._hashed_password = user_data["hashed_password"]
            temp_user._salt = user_data["salt"]

            if not temp_user.verify_password(password):
                return False, "Неверный пароль", None

            return True, f"Вы вошли как '{username}'", user_data["user_id"]

        except Exception as e:
            return False, f"Ошибка авторизации: {e}", None


class PortfolioManager:
    @staticmethod
    def create_portfolio(user_id: int) -> bool:
        try:
            portfolios_data = load_portfolios()
            portfolios = portfolios_data.get("portfolios", [])

            if any(p["user_id"] == user_id for p in portfolios):
                return True

            portfolios.append({"user_id": user_id, "wallets": {}})

            portfolios_data["portfolios"] = portfolios
            save_portfolios(portfolios_data)
            return True

        except Exception as e:
            print(f"Ошибка создания портфеля: {e}")
            return False

    @staticmethod
    def get_user_portfolio(user_id: int) -> Optional[Portfolio]:
        try:
            portfolios_data = load_portfolios()
            portfolios = portfolios_data.get("portfolios", [])

            portfolio_data = next(
                (p for p in portfolios if p["user_id"] == user_id), None
            )
            if not portfolio_data:
                return None

            portfolio = Portfolio(user_id)
            for currency_code, wallet_data in portfolio_data["wallets"].items():
                wallet = Wallet(currency_code, wallet_data["balance"])
                portfolio._wallets[currency_code] = wallet

            return portfolio

        except Exception as e:
            print(f"Ошибка загрузки портфеля: {e}")
            return None

    @staticmethod
    def save_user_portfolio(portfolio: Portfolio) -> bool:
        try:
            portfolios_data = load_portfolios()
            portfolios = portfolios_data.get("portfolios", [])

            portfolio_data = {
                "user_id": portfolio.user_id,
                "wallets": {
                    code: wallet.get_balance_info()
                    for code, wallet in portfolio.wallets.items()
                },
            }

            portfolios = [p for p in portfolios if p["user_id"] != portfolio.user_id]
            portfolios.append(portfolio_data)

            portfolios_data["portfolios"] = portfolios
            save_portfolios(portfolios_data)
            return True

        except Exception as e:
            print(f"Ошибка сохранения портфеля: {e}")
            return False

    @staticmethod
    @log_action(verbose=True)
    def buy_currency(user_id: int, currency_code: str, amount: float) -> Dict[str, Any]:
        if not isinstance(amount, Number):
            raise TypeError("'amount' должен быть числом")
        
        try:
            amount = float(amount)
        except (ValueError, TypeError):
            raise TypeError("'amount' должен быть числом (int или float)")
        
        if amount <= 0:
            raise ValueError("Сумма покупки должна быть положительной")

        get_currency(currency_code)

        portfolio = PortfolioManager.get_user_portfolio(user_id)
        if not portfolio:
            raise ValueError("Портфель не найден")

        if currency_code not in portfolio.wallets:
            portfolio.add_currency(currency_code)

        wallet = portfolio.get_wallet(currency_code)
        if not wallet:
            raise ValueError(f"Ошибка создания кошелька для {currency_code}")

        rate, updated_at = get_fresh_rate("USD", currency_code)
        old_balance = wallet.balance

        wallet.deposit(amount)
        PortfolioManager.save_user_portfolio(portfolio)

        estimated_cost = amount * (1 / rate) if rate else 0

        return {
            "currency": currency_code,
            "amount": amount,
            "rate": 1 / rate,
            "old_balance": old_balance,
            "new_balance": wallet.balance,
            "estimated_cost": estimated_cost,
            "rate_updated_at": updated_at,
        }

    @staticmethod
    @log_action(verbose=True)
    def sell_currency(user_id: int, 
                      currency_code: str, 
                      amount: float) -> Dict[str, Any]:
        if not isinstance(amount, Number):
            raise TypeError("'amount' должен быть числом")
        
        try:
            amount = float(amount)
        except (ValueError, TypeError):
            raise TypeError("'amount' должен быть числом (int или float)")
        
        if amount <= 0:
            raise ValueError("Сумма продажи должна быть положительной")

        get_currency(currency_code)

        portfolio = PortfolioManager.get_user_portfolio(user_id)
        if not portfolio:
            raise ValueError("Портфель не найден")

        wallet = portfolio.get_wallet(currency_code)
        if not wallet:
            raise ValueError(f"У вас нет кошелька '{currency_code}'")

        try:
            rate, updated_at = get_fresh_rate(currency_code, "USD")
        except Exception:
            rate = 0.0
            updated_at = datetime.now().isoformat()

        old_balance = wallet.balance

        wallet.withdraw(amount)
        PortfolioManager.save_user_portfolio(portfolio)

        estimated_revenue = amount * rate

        return {
            "currency": currency_code,
            "amount": amount,
            "rate": rate,
            "old_balance": old_balance,
            "new_balance": wallet.balance,
            "estimated_revenue": estimated_revenue,
            "rate_updated_at": updated_at,
        }