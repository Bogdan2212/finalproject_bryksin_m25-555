#!/usr/bin/env python3

from .cli.interface import CLIInterface
from .core.logging_config import setup_logging


def main():
    setup_logging()
    cli = CLIInterface()

    print("Валютный торговый хаб запущен!")
    print("Введите 'help' для списка команд или 'exit' для выхода.")

    while True:
        try:
            user_input = input("\n> ").strip()

            if not user_input:
                continue

            result = cli.process_command(user_input)

            if result == "exit":
                print("Выход из программы. До свидания!")
                break
            else:
                print(result)

        except KeyboardInterrupt:
            print("\n\nВыход из программы. До свидания!")
            break
        except Exception as e:
            print(f"Неожиданная ошибка: {e}")


if __name__ == "__main__":
    main()