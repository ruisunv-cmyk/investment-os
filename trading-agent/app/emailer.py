from __future__ import annotations

import time

import requests


RESEND_EMAILS_URL = "https://api.resend.com/emails"
MAX_ATTEMPTS = 4
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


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

    for attempt in range(MAX_ATTEMPTS):
        try:
            response = requests.post(
                RESEND_EMAILS_URL,
                headers=headers,
                json=payload,
                timeout=30,
            )
        except requests.RequestException as exc:
            if attempt + 1 == MAX_ATTEMPTS:
                # Never include request headers or credentials in an exception.
                raise RuntimeError(
                    f"Resend email request failed after {MAX_ATTEMPTS} attempts: {type(exc).__name__}"
                ) from exc
            time.sleep(2 ** attempt)
            continue

        if response.ok:
            result = response.json()
            if not isinstance(result, dict) or not result.get("id"):
                raise RuntimeError("Resend returned an unexpected response without an email ID.")
            return result

        try:
            error_payload = response.json()
        except ValueError:
            error_payload = {}
        error_name = (
            str(error_payload.get("name", ""))
            if isinstance(error_payload, dict)
            else ""
        )

        if idempotency_key and error_name == "invalid_idempotent_request":
            # The key was already accepted with an earlier version of this report.
            # Resend rejects the changed payload, which safely prevents a duplicate email.
            return {"id": "already-sent", "deduplicated": True}

        retryable = (
            error_name == "concurrent_idempotent_requests"
            or response.status_code in RETRYABLE_STATUS_CODES
        )
        if retryable and attempt + 1 < MAX_ATTEMPTS:
            time.sleep(2 ** attempt)
            continue

        # Never include credentials in an exception or log.
        raise RuntimeError(
            f"Resend email request failed with HTTP {response.status_code}: {response.text[:500]}"
        )

    raise RuntimeError("Resend email request exhausted its retry attempts.")
