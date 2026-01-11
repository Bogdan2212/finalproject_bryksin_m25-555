import argparse
import shlex
from typing import Optional

from prettytable import PrettyTable

from ..core.currencies import (
    CurrencyNotFoundError,
    get_all_currencies,
    get_currency,
)
from ..core.exceptions import ApiRequestError, InsufficientFundsError
from ..core.usecases import PortfolioManager, UserManager
from ..core.utils import get_fresh_rate
from ..parser_service.config import ParserConfig
from ..parser_service.storage import RatesStorage
from ..parser_service.updater import RatesUpdater


class CLIInterface:
    def __init__(self):
        self.current_user_id: Optional[int] = None
        self.rates_updater = RatesUpdater()
        self.rates_storage = RatesStorage(ParserConfig())

    def process_command(self, command_string: str) -> str:
        try:
            args = shlex.split(command_string)
            if not args:
                return ""

            command = args[0].lower()
            args = args[1:]

            if command == "register":
                return self._register(args)
            elif command == "login":
                return self._login(args)
            elif command == "show-portfolio":
                return self._show_portfolio(args)
            elif command == "buy":
                return self._buy(args)
            elif command == "sell":
                return self._sell(args)
            elif command == "get-rate":
                return self._get_rate(args)
            elif command == "update-rates":
                return self._update_rates(args)
            elif command == "show-rates":
                return self._show_rates(args)
            elif command == "list-currencies":
                return self._list_currencies(args)
            elif command == "help":
                return self._help()
            elif command == "exit":
                return "exit"
            else:
                return f"Неизвестная команда: {command}"

        except Exception as e:
            return f"Ошибка выполнения команды: {e}"

    def _register(self, args: list) -> str:
        try:
            parser = argparse.ArgumentParser(prog="register")
            parser.add_argument("--username", required=True)
            parser.add_argument("--password", required=True)
            parsed_args = parser.parse_args(args)

            success, message = UserManager.register_user(
                parsed_args.username, parsed_args.password
            )
            return message

        except SystemExit:
            return "Использование: register --username <name> --password <pass>"

    def _login(self, args: list) -> str:
        try:
            parser = argparse.ArgumentParser(prog="login")
            parser.add_argument("--username", required=True)
            parser.add_argument("--password", required=True)
            parsed_args = parser.parse_args(args)

            success, message, user_id = UserManager.login_user(
                parsed_args.username, parsed_args.password
            )

            if success:
                self.current_user_id = user_id

            return message

        except SystemExit:
            return "Использование: login --username <name> --password <pass>"

    def _show_portfolio(self, args: list) -> str:
        if not self.current_user_id:
            return "Сначала выполните login"

        try:
            parser = argparse.ArgumentParser(prog="show-portfolio")
            parser.add_argument("--base", default="USD")
            parsed_args = parser.parse_args(args)

            portfolio = PortfolioManager.get_user_portfolio(self.current_user_id)
            if not portfolio or not portfolio.wallets:
                return "Портфель пуст"

            table = PrettyTable()
            table.field_names = ["Валюта", "Баланс", "Стоимость в USD"]

            total_value = 0.0
            base_currency = parsed_args.base.upper()

            for wallet in portfolio.wallets.values():
                balance = wallet.balance
                if wallet.currency_code == base_currency:
                    value = balance
                else:
                    from ..core.utils import get_exchange_rate

                    rate = get_exchange_rate(wallet.currency_code, base_currency)
                    value = balance * rate if rate else 0.0

                total_value += value
                table.add_row(
                    [
                        wallet.currency_code,
                        f"{balance:.4f}",
                        f"{value:.2f} {base_currency}",
                    ]
                )

            result = f"Портфель пользователя (база: {base_currency}):\n"
            result += str(table)
            result += f"\nИТОГО: {total_value:,.2f} {base_currency}"

            return result

        except SystemExit:
            return "Использование: show-portfolio [--base CURRENCY]"

    def _buy(self, args: list) -> str:
        if not self.current_user_id:
            return "Сначала выполните login"

        try:
            parser = argparse.ArgumentParser(prog="buy")
            parser.add_argument("--currency", required=True)
            parser.add_argument("--amount", type=float, required=True)
            parsed_args = parser.parse_args(args)

            result = PortfolioManager.buy_currency(
                self.current_user_id, parsed_args.currency, parsed_args.amount
            )

            output = f"Покупка выполнена: {result['amount']:.4f} {result['currency']}\n"
            output += f"По курсу: {result['rate']:.2f} {result['currency']}/USD\n"
            output += "Изменения в портфеле:\n"
            output += (
                f"- {result['currency']}: было {result['old_balance']:.4f} "
                f"→ стало {result['new_balance']:.4f}\n"
            )
            output += f"Оценочная стоимость покупки: {result['estimated_cost']:.2f} USD"

            return output

        except SystemExit:
            return "Использование: buy --currency CURRENCY --amount AMOUNT"
        except CurrencyNotFoundError as e:
            msg = "Используйте 'list-currencies' для просмотра доступных валют"
            return f"{str(e)}\n{msg}"
        except InsufficientFundsError as e:
            return str(e)
        except ApiRequestError as e:
            return f"{str(e)}\nПовторите попытку позже"
        except ValueError as e:
            return str(e)

    def _sell(self, args: list) -> str:
        if not self.current_user_id:
            return "Сначала выполните login"

        try:
            parser = argparse.ArgumentParser(prog="sell")
            parser.add_argument("--currency", required=True)
            parser.add_argument("--amount", type=float, required=True)
            parsed_args = parser.parse_args(args)

            result = PortfolioManager.sell_currency(
                self.current_user_id, parsed_args.currency, parsed_args.amount
            )

            output = f"Продажа выполнена: {result['amount']:.4f} {result['currency']}\n"
            output += f"По курсу: {result['rate']:.2f} USD/{result['currency']}\n"
            output += "Изменения в портфеле:\n"
            output += (
                f"- {result['currency']}: было {result['old_balance']:.4f} "
                f"→ стало {result['new_balance']:.4f}\n"
            )
            output += f"Оценочная выручка: {result['estimated_revenue']:.2f} USD"

            return output

        except SystemExit:
            return "Использование: sell --currency CURRENCY --amount AMOUNT"
        except CurrencyNotFoundError as e:
            msg = "Используйте 'list-currencies' для просмотра доступных валют"
            return f"{str(e)}\n{msg}"
        except InsufficientFundsError as e:
            return str(e)
        except ApiRequestError as e:
            return f"{str(e)}\nПовторите попытку позже"
        except ValueError as e:
            return str(e)

    def _get_rate(self, args: list) -> str:
        try:
            parser = argparse.ArgumentParser(prog="get-rate")
            parser.add_argument("--from", dest="from_currency", required=True)
            parser.add_argument("--to", dest="to_currency", required=True)
            parsed_args = parser.parse_args(args)

            rate, updated_at = get_fresh_rate(
                parsed_args.from_currency, parsed_args.to_currency
            )

            from_currency = get_currency(parsed_args.from_currency)
            to_currency = get_currency(parsed_args.to_currency)

            result = f"Курс {from_currency.code}→{to_currency.code}: {rate:.8f}\n"
            result += f"Обновлено: {updated_at}\n\n"
            result += "Информация о валютах:\n"
            result += f"- {from_currency.get_display_info()}\n"
            result += f"- {to_currency.get_display_info()}"

            return result

        except SystemExit:
            return "Использование: get-rate --from CURRENCY --to CURRENCY"
        except CurrencyNotFoundError as e:
            msg = "Используйте 'list-currencies' для просмотра доступных валют"
            return f"{str(e)}\n{msg}"
        except ApiRequestError as e:
            return f"{str(e)}\nПовторите попытку позже"

    def _update_rates(self, args: list) -> str:
        try:
            parser = argparse.ArgumentParser(prog="update-rates")
            parser.add_argument("--source", choices=["coingecko", "exchangerate"])
            parsed_args = parser.parse_args(args)

            source = parsed_args.source if hasattr(parsed_args, "source") else None

            results = self.rates_updater.run_update(source)

            output = "Обновление курсов:\n"
            total_rates = 0
            has_errors = False

            for client_name, result in results.items():
                if isinstance(result, int):
                    output += f"- {client_name}: OK ({result} курсов)\n"
                    total_rates += result
                else:
                    output += f"- {client_name}: ERROR - {result}\n"
                    has_errors = True

            if has_errors:
                output += f"\nОбновление завершено с ошибками. Всего: {total_rates}"
            else:
                output += f"\nОбновление успешно. Всего: {total_rates}"

            return output

        except SystemExit:
            msg = "Использование: update-rates [--source coingecko|exchangerate]"
            return msg
        except Exception as e:
            return f"Ошибка обновления курсов: {str(e)}"

    def _show_rates(self, args: list) -> str:
        try:
            parser = argparse.ArgumentParser(prog="show-rates")
            parser.add_argument("--currency")
            parser.add_argument("--top", type=int)
            parser.add_argument("--base", default="USD")
            parsed_args = parser.parse_args(args)

            current_rates = self.rates_storage.load_current_rates()

            if not current_rates.get("pairs"):
                msg = "Локальный кеш курсов пуст. Выполните 'update-rates'"
                return msg

            pairs = current_rates["pairs"]
            last_refresh = current_rates.get("last_refresh", "Неизвестно")

            if parsed_args.currency:
                currency = parsed_args.currency.upper()
                filtered_pairs = {
                    k: v
                    for k, v in pairs.items()
                    if k.startswith(f"{currency}_") or k.endswith(f"_{currency}")
                }
                if not filtered_pairs:
                    return f"Курс для '{currency}' не найден в кеше."
                pairs = filtered_pairs

            sorted_pairs = sorted(
                pairs.items(), key=lambda x: x[1]["rate"], reverse=True
            )

            if parsed_args.top:
                sorted_pairs = sorted_pairs[: parsed_args.top]

            table = PrettyTable()
            table.field_names = ["Пара валют", "Курс", "Обновлено", "Источник"]

            for pair, data in sorted_pairs:
                table.add_row(
                    [
                        pair,
                        f"{data['rate']:.6f}",
                        data["updated_at"][:19],
                        data.get("source", "Unknown"),
                    ]
                )

            result = f"Курсы из кеша (обновлено: {last_refresh[:19]}):\n"
            result += str(table)
            return result

        except SystemExit:
            msg = "Использование: show-rates [--currency CURRENCY] [--top N]"
            return msg

    def _list_currencies(self, args: list) -> str:
        try:
            currencies = get_all_currencies()
            table = PrettyTable()
            table.field_names = ["Код", "Тип", "Название", "Доп. информация"]

            for currency in currencies.values():
                if hasattr(currency, "issuing_country"):
                    extra_info = f"Страна: {currency.issuing_country}"
                    ctype = "FIAT"
                else:
                    extra_info = f"Алгоритм: {currency.algorithm}"
                    ctype = "CRYPTO"

                table.add_row(
                    [currency.code, ctype, currency.name, extra_info]
                )

            return f"Доступные валюты:\n{table}"

        except Exception as e:
            return f"Ошибка получения списка валют: {e}"

    def _help(self) -> str:
        return """
Доступные команды:
  register --username NAME --password PASS  - Регистрация
  login --username NAME --password PASS     - Вход
  show-portfolio [--base CURRENCY]          - Показать портфель
  buy --currency CURRENCY --amount AMOUNT   - Купить валюту
  sell --currency CURRENCY --amount AMOUNT  - Продать валюту
  get-rate --from CURRENCY --to CURRENCY    - Получить курс
  update-rates [--source SOURCE]            - Обновить курсы валют
  show-rates [--currency C] [--top N]       - Показать курсы из кеша
  list-currencies                           - Список доступных валют
  help                                      - Эта справка
  exit                                      - Выход

Источники для update-rates:
  coingecko     - Криптовалюты (BTC, ETH, SOL и др.)
  exchangerate  - Фиатные валюты (EUR, GBP, RUB и др.)
"""