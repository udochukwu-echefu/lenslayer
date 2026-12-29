from __future__ import annotations

from html import escape

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import Settings
from .models import EmailDelivery, Membership, Notification, User


def absolute_action_url(settings: Settings, action_url: str) -> str:
    if not action_url:
        return ""
    if action_url.startswith(("https://", "http://")):
        return action_url
    return f"{settings.dashboard_url.rstrip('/')}/{action_url.lstrip('/')}"


def queue_email(
    session: Session,
    settings: Settings,
    *,
    organization_id: str,
    recipient: str,
    kind: str,
    subject: str,
    message: str,
    action_url: str = "",
    user_id: str | None = None,
) -> EmailDelivery | None:
    if settings.email_backend.lower() == "disabled" or not recipient:
        return None
    if user_id is not None:
        wants_email = session.scalar(select(Membership.email_notifications).where(
            Membership.organization_id == organization_id, Membership.user_id == user_id))
        if wants_email is False:
            return None
    url = absolute_action_url(settings, action_url)
    action = f' <a href="{escape(url, quote=True)}">Open LensLayer</a>' if url else ""
    text_action = f"\n\nOpen LensLayer: {url}" if url else ""
    delivery = EmailDelivery(
        organization_id=organization_id,
        user_id=user_id,
        kind=kind,
        recipient=recipient,
        subject=subject,
        text_body=f"{message}{text_action}",
        html_body=f"<p>{escape(message)}</p>{action}",
        action_url=url,
    )
    session.add(delivery)
    return delivery


class ResendEmailSender:
    def __init__(self, settings: Settings):
        self.settings = settings

    def send(self, delivery: EmailDelivery) -> str:
        with httpx.Client(timeout=15.0) as client:
            response = client.post(
                f"{self.settings.resend_api_url.rstrip('/')}/emails",
                headers={
                    "Authorization": f"Bearer {self.settings.resend_api_key}",
                    "Idempotency-Key": delivery.id,
                },
                json={
                    "from": self.settings.resend_from_email,
                    "to": [delivery.recipient],
                    "subject": delivery.subject,
                    "html": delivery.html_body,
                    "text": delivery.text_body,
                },
            )
            response.raise_for_status()
            payload = response.json()
        message_id = payload.get("id") if isinstance(payload, dict) else None
        if not isinstance(message_id, str) or not message_id:
            raise RuntimeError("Resend returned an invalid response.")
        return message_id


def enqueue_notification(
    session,
    settings: Settings,
    *,
    organization_id: str,
    user_id: str,
    contract_id: str | None,
    kind: str,
    title: str,
    message: str,
    action_url: str,
) -> None:
    session.add(
        Notification(
            organization_id=organization_id,
            user_id=user_id,
            contract_id=contract_id,
            kind=kind,
            title=title,
            message=message,
            action_url=action_url,
        )
    )
    user = session.get(User, user_id)
    queue_email(
        session,
        settings,
        organization_id=organization_id,
        user_id=user_id,
        recipient=user.email if user else "",
        kind=kind,
        subject=title,
        message=message,
        action_url=action_url,
    )
