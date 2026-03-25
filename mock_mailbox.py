"""
Мок-хранилище переписок для демо агента follow-up.
В проде замените на IMAP/Graph API и свою БД.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any


@dataclass
class MailThread:
    thread_id: str
    subject: str
    peer_email: str
    peer_name: str
    folder: str
    last_outbound_at: datetime
    waiting_for_reply_since: datetime
    labels: list[str] = field(default_factory=list)
    do_not_disturb: bool = False
    dnd_reason: str | None = None
    notes: str = ""

    def age_days(self, now: datetime) -> float:
        return (now - self.waiting_for_reply_since).total_seconds() / 86400.0


def _utc(days_ago: float) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=days_ago)


def load_demo_threads() -> dict[str, MailThread]:
    """Предзаполненные треды: разные сценарии для агента."""
    return {
        "t1": MailThread(
            thread_id="t1",
            subject="Коммерческое предложение по интеграции",
            peer_email="client@example.com",
            peer_name="Иван Петров",
            folder="Ожидаем ответ",
            last_outbound_at=_utc(10),
            waiting_for_reply_since=_utc(10),
            labels=["sales", "hot"],
            notes="Отправили КП, ждём обратной связи.",
        ),
        "t2": MailThread(
            thread_id="t2",
            subject="Уточнение по договору",
            peer_email="legal@partner.ru",
            peer_name="Юр. отдел партнёра",
            folder="Ожидаем ответ",
            last_outbound_at=_utc(4),
            waiting_for_reply_since=_utc(4),
            labels=["legal"],
            notes="Попросили правки в пункте 7.2.",
        ),
        "t3": MailThread(
            thread_id="t3",
            subject="Re: Не беспокойте до понедельника",
            peer_email="busy@corp.com",
            peer_name="Мария Сидорова",
            folder="Ожидаем ответ",
            last_outbound_at=_utc(14),
            waiting_for_reply_since=_utc(14),
            labels=["sales"],
            do_not_disturb=True,
            dnd_reason="Клиент в письме попросил не писать до выхода из отпуска.",
            notes="В последнем ответе клиента: «не пишите до 1 апреля».",
        ),
    }


class MockMailbox:
    def __init__(self, threads: dict[str, MailThread] | None = None) -> None:
        self._threads = threads or load_demo_threads()
        self._sent_reminders: list[dict[str, Any]] = []
        self._internal_notes: list[dict[str, Any]] = []

    def now(self) -> datetime:
        return datetime.now(timezone.utc)

    def list_threads_in_folder(self, folder: str) -> list[MailThread]:
        return [t for t in self._threads.values() if t.folder == folder]

    def get_thread(self, thread_id: str) -> MailThread | None:
        return self._threads.get(thread_id)

    def stale_threads(self, folder: str, min_age_days: float) -> list[MailThread]:
        now = self.now()
        out: list[MailThread] = []
        for t in self.list_threads_in_folder(folder):
            if t.age_days(now) >= min_age_days:
                out.append(t)
        return sorted(out, key=lambda x: x.waiting_for_reply_since)

    def record_reminder(self, thread_id: str, body: str) -> None:
        self._sent_reminders.append(
            {
                "thread_id": thread_id,
                "body": body,
                "at": self.now().isoformat(),
            }
        )

    def record_internal(self, thread_id: str, message: str) -> None:
        self._internal_notes.append(
            {
                "thread_id": thread_id,
                "message": message,
                "at": self.now().isoformat(),
            }
        )

    def reminders_log(self) -> list[dict[str, Any]]:
        return list(self._sent_reminders)

    def internal_log(self) -> list[dict[str, Any]]:
        return list(self._internal_notes)
