"""
Точка входа: загрузка .env, мок-ящик, запуск агента follow-up.

Пример:
  set OPENAI_API_KEY=...
  python main.py
  python main.py --min-days 5 --folder "Ожидаем ответ"
"""

from __future__ import annotations

import argparse
import json

from dotenv import load_dotenv

from agent import run_daily_followup, snapshot_actions
from mock_mailbox import MockMailbox


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Агент follow-up по почте (демо + LangChain)")
    parser.add_argument("--folder", default="Ожидаем ответ", help="Папка/метка для отбора")
    parser.add_argument("--min-days", type=float, default=7.0, help="Мин. дней без ответа")
    parser.add_argument(
        "--extra",
        default="",
        help="Доп. инструкции агенту (строка)",
    )
    parser.add_argument(
        "--print-log",
        action="store_true",
        help="После прогона вывести JSON логов напоминаний и внутренних уведомлений",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Подробный вывод графа агента (LangChain debug)",
    )
    args = parser.parse_args()

    mailbox = MockMailbox()
    print("--- Запуск агента ---\n")
    output = run_daily_followup(
        mailbox,
        folder=args.folder,
        min_age_days=args.min_days,
        extra_instructions=args.extra,
        debug=args.debug,
    )
    print("\n--- Итог агента ---\n")
    print(output)
    if args.print_log:
        print("\n--- Лог действий (демо) ---\n")
        print(json.dumps(snapshot_actions(mailbox), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
