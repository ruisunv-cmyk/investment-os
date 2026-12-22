import unittest
from unittest.mock import patch

from app.emailer import send_email


class FakeResponse:
    def __init__(self, status_code, payload, text=""):
        self.status_code = status_code
        self.ok = 200 <= status_code < 400
        self._payload = payload
        self.text = text

    def json(self):
        return self._payload


class EmailerTests(unittest.TestCase):
    def test_changed_payload_conflict_is_treated_as_already_sent(self):
        conflict = FakeResponse(
            409,
            {
                "name": "invalid_idempotent_request",
                "message": "The idempotency key was already used with a different payload.",
            },
        )
        with patch("app.emailer.requests.post", return_value=conflict) as post:
            result = send_email(
                "api-key",
                "sender@example.com",
                "recipient@example.com",
                "Daily report",
                "A refreshed report body",
                idempotency_key="investment-os:2026-12-22:post_market:scheduled",
            )

        self.assertEqual(result, {"id": "already-sent", "deduplicated": True})
        self.assertEqual(post.call_count, 1)

    def test_server_error_is_retried_then_succeeds(self):
        failed = FakeResponse(503, {"name": "application_error"}, "temporarily unavailable")
        success = FakeResponse(200, {"id": "email-123"})
        with (
            patch("app.emailer.requests.post", side_effect=[failed, success]) as post,
            patch("app.emailer.time.sleep"),
        ):
            result = send_email(
                "api-key",
                "sender@example.com",
                "recipient@example.com",
                "Daily report",
                "Report body",
                idempotency_key="investment-os:2026-12-22:post_market:scheduled",
            )

        self.assertEqual(result, {"id": "email-123"})
        self.assertEqual(post.call_count, 2)
        self.assertEqual(
            post.call_args_list[0].kwargs["headers"]["Idempotency-Key"],
            post.call_args_list[1].kwargs["headers"]["Idempotency-Key"],
        )

    def test_concurrent_idempotent_request_is_retried(self):
        in_progress = FakeResponse(
            409,
            {"name": "concurrent_idempotent_requests"},
            "another request is in progress",
        )
        success = FakeResponse(200, {"id": "email-456"})
        with (
            patch("app.emailer.requests.post", side_effect=[in_progress, success]) as post,
            patch("app.emailer.time.sleep"),
        ):
            result = send_email(
                "api-key",
                "sender@example.com",
                "recipient@example.com",
                "Daily report",
                "Report body",
                idempotency_key="investment-os:2026-12-22:pre_market:scheduled",
            )

        self.assertEqual(result, {"id": "email-456"})
        self.assertEqual(post.call_count, 2)

    def test_missing_email_configuration_fails_before_request(self):
        with patch("app.emailer.requests.post") as post:
            with self.assertRaisesRegex(RuntimeError, "configuration is incomplete"):
                send_email("", "sender@example.com", "recipient@example.com", "Subject", "Body")
        post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
