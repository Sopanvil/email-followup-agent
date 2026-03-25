"""
Инструменты LangChain для агента follow-up по почте.
"""

from __future__ import annotations

import json
from typing import Any

from langchain_core.tools import tool

from mock_mailbox import MockMailbox


def build_mail_tools(mailbox: MockMailbox):
    @tool
    def list_stale_threads(folder: str, min_age_days: float) -> str:
        """Список тредов в папке, где ожидание ответа дольше min_age_days (суток)."""
        rows = mailbox.stale_threads(folder, min_age_days)
        now = mailbox.now()
        payload: list[dict[str, Any]] = []
        for t in rows:
            payload.append(
                {
                    "thread_id": t.thread_id,
                    "subject": t.subject,
                    "peer": f"{t.peer_name} <{t.peer_email}>",
                    "age_days": round(t.age_days(now), 2),
                    "do_not_disturb": t.do_not_disturb,
                    "dnd_reason": t.dnd_reason,
                    "labels": t.labels,
                    "notes": t.notes,
                }
            )
        return json.dumps(payload, ensure_ascii=False, indent=2)

    @tool
    def get_thread_details(thread_id: str) -> str:
        """Полные детали переписки по thread_id (для решения: напоминание или эскалация)."""
        t = mailbox.get_thread(thread_id)
        if not t:
            return json.dumps({"error": "thread not found", "thread_id": thread_id})
        now = mailbox.now()
        data = {
            "thread_id": t.thread_id,
            "subject": t.subject,
            "peer_name": t.peer_name,
            "peer_email": t.peer_email,
            "folder": t.folder,
            "age_days": round(t.age_days(now), 2),
            "waiting_for_reply_since": t.waiting_for_reply_since.isoformat(),
            "do_not_disturb": t.do_not_disturb,
            "dnd_reason": t.dnd_reason,
            "labels": t.labels,
            "notes": t.notes,
        }
        return json.dumps(data, ensure_ascii=False, indent=2)

    @tool
    def send_client_reminder(thread_id: str, body: str) -> str:
        """
        Отправить клиенту вежливое напоминание по треду (в демо — запись в лог отправок).
        body — текст письма целиком на русском.
        """
        t = mailbox.get_thread(thread_id)
        if not t:
            return f"Ошибка: нет треда {thread_id}"
        if t.do_not_disturb:
            return (
                f"Отказ: у треда {thread_id} включён режим «не беспокоить». "
                "Не отправляйте напоминание; используйте эскалацию или отложите."
            )
        mailbox.record_reminder(thread_id, body)
        return f"Напоминание зафиксировано для {thread_id}."

    @tool
    def notify_internal_owner(thread_id: str, message: str) -> str:
        """
        Внутреннее уведомление менеджеру/владельцу сделки (демо — лог).
        Используйте при эскалации, DND или неясной ситуации.
        """
        t = mailbox.get_thread(thread_id)
        if not t:
            return f"Ошибка: нет треда {thread_id}"
        mailbox.record_internal(thread_id, message)
        return f"Внутреннее уведомление записано для {thread_id}."

    @tool
    def defer_followup(thread_id: str, reason: str) -> str:
        """Отложить follow-up (например, ждём событие от клиента); только фиксация решения в логе."""
        mailbox.record_internal(
            thread_id,
            f"[ОТЛОЖЕНО] {reason}",
        )
        return f"Follow-up по {thread_id} отложен: {reason}"

    return [
        list_stale_threads,
        get_thread_details,
        send_client_reminder,
        notify_internal_owner,
        defer_followup,
    ]
