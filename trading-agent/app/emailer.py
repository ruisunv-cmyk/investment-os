import resend


def send_email(
    api_key: str,
    sender: str,
    recipient: str,
    subject: str,
    body: str,
    html_body: str | None = None,
) -> None:
    if not all((api_key, sender, recipient)):
        raise RuntimeError("Email configuration is incomplete.")
    resend.api_key = api_key
    params = {
        "from": sender,
        "to": [recipient],
        "subject": subject,
        "text": body,
    }
    if html_body:
        params["html"] = html_body
    resend.Emails.send(params)
