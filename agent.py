"""
Агент LangChain: обход «протухших» тредов и решения (напоминание / эскалация / отложить).
"""

from __future__ import annotations

from langchain.agents import create_agent
from langchain_core.messages import AIMessage, HumanMessage
from langchain_openai import ChatOpenAI

from mock_mailbox import MockMailbox
from tools import build_mail_tools

SYSTEM = """Ты автономный агент автоматизации почты (follow-up по «зависшим» перепискам).

Правила:
- Сначала получи список тредов через list_stale_threads с параметрами из задачи пользователя (папка и min_age_days).
- Для каждого кандидата при необходимости вызови get_thread_details.
- Если у треда do_not_disturb=true или в тексте/причине явный запрос не писать — НЕ вызывай send_client_reminder; лучше notify_internal_owner или defer_followup.
- Если клиент ждёт вежливого напоминания — составь короткое письмо на русском и вызови send_client_reminder.
- При сомнениях или риске конфликта — notify_internal_owner с кратким резюме.
- Отвечай пользователю в конце кратким итогом: что сделано по каждому треду.

Инструменты возвращают JSON или текст — опирайся на них буквально."""


def build_agent(
    mailbox: MockMailbox,
    model: str = "gpt-4o-mini",
    temperature: float = 0.2,
    *,
    debug: bool = False,
):
    llm = ChatOpenAI(model=model, temperature=temperature)
    tools = build_mail_tools(mailbox)
    return create_agent(
        llm,
        tools=tools,
        system_prompt=SYSTEM,
        debug=debug,
    )


def _final_text_from_result(result: dict) -> str:
    msgs = result.get("messages") or []
    for m in reversed(msgs):
        if isinstance(m, AIMessage):
            c = m.content
            if c:
                return str(c)
    if msgs:
        return str(getattr(msgs[-1], "content", msgs[-1]))
    return str(result)


def run_daily_followup(
    mailbox: MockMailbox,
    folder: str = "Ожидаем ответ",
    min_age_days: float = 7.0,
    extra_instructions: str = "",
    *,
    debug: bool = False,
) -> str:
    """Запуск одного прогона проверки."""
    agent = build_agent(mailbox, debug=debug)
    user_msg = (
        f"Задача: ежедневная проверка папки «{folder}». "
        f"Считать «протухшими» треды, где нет ответа дольше {min_age_days} суток. "
        f"Обработай все подходящие треды. {extra_instructions}".strip()
    )
    result = agent.invoke({"messages": [HumanMessage(content=user_msg)]})
    return _final_text_from_result(result if isinstance(result, dict) else {"messages": []})


def snapshot_actions(mailbox: MockMailbox) -> dict:
    """Для демо: что накопилось в логах после прогона."""
    return {
        "reminders": mailbox.reminders_log(),
        "internal": mailbox.internal_log(),
    }
