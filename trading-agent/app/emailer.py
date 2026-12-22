import resend


def send_email(api_key: str, sender: str, recipient: str, subject: str, body: str) -> None:
    if not all((api_key, sender, recipient)):
        raise RuntimeError("Email configuration is incomplete.")
    resend.api_key = api_key
    resend.Emails.send({"from": sender, "to": [recipient], "subject": subject, "text": body})
