"""A business emails the person their verification link from the dashboard.

Against Postgres in a throwaway schema, like the other API tests, and skipped
when it is not reachable. No mail leaves: SMTP is replaced by a recorder.
"""

import smtplib

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.db.models import AuditEvent, Verification, VerificationStatus
from tests.test_console_verifications import (  # noqa: F401 (fixtures)
    _reachable,
    auth,
    client,
    client_key,
    db_session,
    open_verification,
)

pytestmark = pytest.mark.skipif(not _reachable(), reason="needs the local Postgres")


@pytest.fixture()
def outbox(monkeypatch):
    sent: list = []

    class FakeSMTP:
        def __init__(self, host, port, timeout=None): pass
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def starttls(self, context=None): pass
        def login(self, user, password): pass
        def send_message(self, message): sent.append(message)

    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    for name, value in {"EMAIL_ENABLED": True, "SMTP_HOST": "smtp.test", "EMAIL_FROM": "Zener ID <no-reply@zenerid.test>"}.items():
        monkeypatch.setattr(settings, name, value)
    return sent


@pytest.fixture()
def acme(client):
    """Acme's API key, dashboard token, and one open verification for Amina."""
    key, token = client_key(client, "ops@acme.example.com", "Acme")
    verification = open_verification(client, key, "Amina", "Wanjiru")
    return token, verification


def send(client, token, reference, **body):
    return client.post(f"/v1/verifications/{reference}/send-link", json={"email": "amina@example.com", **body}, headers=auth(token))


def test_the_link_is_emailed_on_the_business_behalf(client, db_session, acme, outbox):
    token, verification = acme
    response = send(client, token, verification["reference"], note="As discussed, the last step.")
    assert response.status_code == 200, response.text
    assert response.json() == {"sent_to": "amina@example.com"}

    [message] = outbox
    assert message["To"] == "amina@example.com"
    # From the verified sender, named after the business; answers go to the business.
    assert message["From"] == "Acme Ltd via Zener ID <no-reply@zenerid.test>"
    assert message["Reply-To"] == "ops@acme.example.com"
    assert message["Subject"] == "Acme Ltd: please verify your identity"
    html = message.get_body(("html",)).get_content()
    text = message.get_body(("plain",)).get_content()
    for part in (html, text):
        assert verification["session_url"] in part and "Amina" in part and "As discussed, the last step." in part

    event = db_session.scalar(select(AuditEvent).where(AuditEvent.event_type == "verification.link_emailed"))
    assert event.payload["to"] == "amina@example.com" and event.payload["by"] == "ops@acme.example.com"


def test_only_the_owner_can_send_and_only_while_the_link_works(client, db_session, acme, outbox):
    token, verification = acme
    _, other = client_key(client, "ops@beta.example.com", "Beta")
    assert send(client, other, verification["reference"]).status_code == 404

    row = db_session.scalar(select(Verification).where(Verification.reference == verification["reference"]))
    row.status = VerificationStatus.passed
    db_session.commit()
    assert send(client, token, verification["reference"]).status_code == 409
    assert outbox == []


def test_a_bad_address_and_email_switched_off_are_refused(client, acme, outbox, monkeypatch):
    token, verification = acme
    assert send(client, token, verification["reference"], email="not-an-address").status_code == 422
    monkeypatch.setattr(settings, "EMAIL_ENABLED", False)
    assert send(client, token, verification["reference"]).status_code == 503
    assert outbox == []


def test_a_failed_send_says_so(client, acme, outbox, monkeypatch):
    token, verification = acme

    def broken(*a, **k):
        raise OSError("down")

    monkeypatch.setattr(smtplib, "SMTP", broken)
    assert send(client, token, verification["reference"]).status_code == 502


def test_the_preview_is_the_email_and_sends_nothing(client, acme, outbox):
    token, verification = acme
    response = client.post(
        f"/v1/verifications/{verification['reference']}/send-link/preview", json={"note": "Hi"}, headers=auth(token)
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["subject"] == "Acme Ltd: please verify your identity"
    assert body["from_name"] == "Acme Ltd via Zener ID" and body["reply_to"] == "ops@acme.example.com"
    assert verification["session_url"] in body["html"] and "Hi" in body["html"]
    assert outbox == []
