from __future__ import annotations

import requests


RESEND_EMAILS_URL = "https://api.resend.com/emails"


def send_email(
    api_key: str,
    sender: str,
    recipient: str,
    subject: str,
    body: str,
    html_body: str | None = None,
    idempotency_key: str | None = None,
) -> dict[str, object]:
    if not all((api_key, sender, recipient)):
        raise RuntimeError("Email configuration is incomplete.")

    payload: dict[str, object] = {
        "from": sender,
        "to": [recipient],
        "subject": subject,
        "text": body,
    }
    if html_body:
        payload["html"] = html_body

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    if idempotency_key:
        headers["Idempotency-Key"] = idempotency_key

    response = requests.post(
        RESEND_EMAILS_URL,
        headers=headers,
        json=payload,
        timeout=30,
    )
    if not response.ok:
        # Never include credentials in an exception or log.
        raise RuntimeError(f"Resend email request failed with HTTP {response.status_code}: {response.text[:500]}")
    result = response.json()
    if not isinstance(result, dict) or not result.get("id"):
        raise RuntimeError("Resend returned an unexpected response without an email ID.")
    return result
