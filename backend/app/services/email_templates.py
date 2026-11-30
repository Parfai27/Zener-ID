"""The emails the service sends, as HTML with a plain-text twin.

Email clients are not browsers: layout is tables, every style is inline, there
is no web font (Manrope and Inter are asked for, with safe fallbacks), and the
logo travels inside the message (a cid: image) so nothing is loaded from a
server and no client blocks it as a remote image.
"""

from dataclasses import dataclass
from html import escape
from pathlib import Path

# Zener ID brand colours.
PINE = "#06302b"  # Deep Pine
EVERGREEN = "#0f5246"
MINT = "#2fe0a8"
PAPER = "#f3f7f2"
INK = "#0b1614"
BODY = "#34413e"
MUTED = "#66746f"
LINE = "#e2e8e5"
TINT = "#e7f5ef"

HEADING_FONT = "Manrope, 'Segoe UI', Helvetica, Arial, sans-serif"
TEXT_FONT = "Inter, 'Segoe UI', Helvetica, Arial, sans-serif"

LOGO_CID = "zenerid-logo"
LOGO_PNG = Path(__file__).with_name("email_assets") / "zenerid-logo-light.png"


@dataclass(frozen=True)
class Email:
    subject: str
    text: str
    html: str
    # Images the HTML refers to as cid:<key>, as PNG bytes.
    images: dict[str, bytes]


def _logo() -> dict[str, bytes]:
    try:
        return {LOGO_CID: LOGO_PNG.read_bytes()}
    except OSError:
        return {}


def _layout(*, preheader: str, content: str, footer: str, has_logo: bool) -> str:
    logo = (
        f'<img src="cid:{LOGO_CID}" width="160" height="24" alt="Zener ID" '
        'style="display:block;border:0;outline:none;width:160px;height:auto;">'
        if has_logo
        else f'<span style="font-family:{HEADING_FONT};font-size:22px;font-weight:800;color:{PAPER};">Zener ID</span>'
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light only">
<meta name="supported-color-schemes" content="light">
<title>Zener ID</title>
</head>
<body style="margin:0;padding:0;background:{PAPER};-webkit-text-size-adjust:100%;">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:{PAPER};">{escape(preheader)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{PAPER};">
  <tr>
    <td align="center" style="padding:32px 16px;">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:560px;">
        <tr>
          <td style="background:{PINE};border-radius:16px 16px 0 0;padding:26px 36px;">{logo}</td>
        </tr>
        <tr>
          <td style="background:#ffffff;border:1px solid {LINE};border-top:0;border-radius:0 0 16px 16px;padding:36px;">
{content}
          </td>
        </tr>
        <tr>
          <td style="padding:22px 12px 0;font-family:{TEXT_FONT};font-size:12px;line-height:18px;color:{MUTED};text-align:center;">
{footer}
          </td>
        </tr>
      </table>
    </td>
  </tr>
</table>
</body>
</html>"""


def password_reset(*, link: str, minutes: int, email: str, first_name: str | None = None) -> Email:
    """The email with the link for choosing a new password."""
    greeting = f"Hi {first_name.strip()}," if first_name and first_name.strip() else "Hi,"
    images = _logo()
    href = escape(link, quote=True)

    content = f"""            <h1 style="margin:0 0 18px;font-family:{HEADING_FONT};font-size:24px;line-height:30px;font-weight:800;color:{INK};">Reset your password</h1>
            <p style="margin:0 0 14px;font-family:{TEXT_FONT};font-size:15px;line-height:24px;color:{BODY};">{escape(greeting)}</p>
            <p style="margin:0 0 26px;font-family:{TEXT_FONT};font-size:15px;line-height:24px;color:{BODY};">
              Someone asked to reset the password for the Zener ID account
              <strong style="color:{INK};">{escape(email)}</strong>. Choose a new password with the button below.
            </p>
            <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 26px;">
              <tr>
                <td align="center" bgcolor="{PINE}" style="border-radius:10px;">
                  <a href="{href}" target="_blank" style="display:inline-block;padding:14px 28px;font-family:{TEXT_FONT};font-size:15px;font-weight:600;line-height:20px;color:#ffffff;text-decoration:none;border-radius:10px;">Set a new password</a>
                </td>
              </tr>
            </table>
            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 26px;">
              <tr>
                <td style="background:{TINT};border-left:3px solid {MINT};border-radius:8px;padding:12px 16px;font-family:{TEXT_FONT};font-size:13.5px;line-height:21px;color:{PINE};">
                  The link works <strong>once</strong> and expires in <strong>{minutes} minutes</strong>.
                </td>
              </tr>
            </table>
            <p style="margin:0 0 8px;font-family:{TEXT_FONT};font-size:13px;line-height:20px;color:{MUTED};">If the button does not work, copy this address into your browser:</p>
            <p style="margin:0 0 26px;font-family:{TEXT_FONT};font-size:13px;line-height:20px;word-break:break-all;"><a href="{href}" target="_blank" style="color:{EVERGREEN};text-decoration:underline;">{escape(link)}</a></p>
            <hr style="border:0;border-top:1px solid {LINE};margin:0 0 20px;">
            <p style="margin:0;font-family:{TEXT_FONT};font-size:13px;line-height:20px;color:{MUTED};">
              Did not ask for this? Ignore this email: your password stays as it is, and nobody can change it without this link.
            </p>"""

    footer = """            Zener ID · Identity verification and AML screening<br>
            You received this because a password reset was requested for your account."""

    text = (
        f"{greeting}\n\n"
        f"Someone asked to reset the password for the Zener ID account {email}.\n\n"
        f"Open this link to choose a new one (it works once, for {minutes} minutes):\n{link}\n\n"
        "If it was not you, ignore this message and your password stays as it is.\n\n"
        "Zener ID"
    )

    return Email(
        subject="Reset your Zener ID password",
        text=text,
        html=_layout(
            preheader=f"Choose a new password. The link expires in {minutes} minutes.",
            content=content,
            footer=footer,
            has_logo=bool(images),
        ),
        images=images,
    )


def verification_invite(
    *, first_name: str | None, business: str, link: str, expires: str | None, note: str | None = None
) -> Email:
    """The email a business sends someone it wants verified, with their link."""
    name = first_name.strip() if first_name and first_name.strip() else None
    greeting = f"Hello {name}," if name else "Hello,"
    images = _logo()
    href = escape(link, quote=True)
    biz = escape(business)

    note_html = ""
    if note and note.strip():
        note_html = f"""            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 24px;">
              <tr>
                <td style="background:{TINT};border-left:3px solid {MINT};border-radius:8px;padding:12px 16px;font-family:{TEXT_FONT};font-size:14px;line-height:22px;color:{INK};">
                  {escape(note.strip()).replace(chr(10), "<br>")}
                  <div style="margin-top:6px;font-size:12.5px;color:{MUTED};">{biz}</div>
                </td>
              </tr>
            </table>
"""

    def step(number: int, title: str, text: str) -> str:
        return f"""                <td width="33%" valign="top" style="padding:0 6px;text-align:center;font-family:{TEXT_FONT};">
                  <div style="display:inline-block;width:30px;height:30px;line-height:30px;border-radius:15px;background:{PINE};color:#ffffff;font-weight:700;font-size:14px;">{number}</div>
                  <div style="margin-top:8px;font-size:14px;font-weight:700;color:{INK};">{title}</div>
                  <div style="margin-top:2px;font-size:12.5px;line-height:18px;color:{MUTED};">{text}</div>
                </td>"""

    def need(text: str) -> str:
        return f"""                    <tr><td style="padding:3px 0;font-family:{TEXT_FONT};font-size:14px;line-height:20px;color:{INK};"><span style="color:{EVERGREEN};font-weight:700;">&#10003;</span>&nbsp; {text}</td></tr>"""

    until = (
        f'<p style="margin:0 0 26px;font-family:{TEXT_FONT};font-size:13px;line-height:20px;color:{MUTED};text-align:center;">'
        f'This link works until <strong style="color:{INK};">{escape(expires)}</strong>.</p>'
        if expires
        else ""
    )

    content = f"""            <h1 style="margin:0 0 16px;font-family:{HEADING_FONT};font-size:24px;line-height:30px;font-weight:800;color:{INK};">{escape(greeting)}</h1>
            <p style="margin:0 0 24px;font-family:{TEXT_FONT};font-size:15px;line-height:24px;color:{BODY};">
              <strong style="color:{INK};">{biz}</strong> asks you to confirm your identity. It is a short check you do online,
              from your phone or computer, and takes about <strong style="color:{INK};">3 minutes</strong>.
            </p>
{note_html}            <table role="presentation" cellpadding="0" cellspacing="0" border="0" align="center" style="margin:0 auto 12px;">
              <tr>
                <td align="center" bgcolor="{PINE}" style="border-radius:999px;">
                  <a href="{href}" target="_blank" style="display:inline-block;padding:15px 34px;font-family:{TEXT_FONT};font-size:16px;font-weight:700;line-height:20px;color:#ffffff;text-decoration:none;border-radius:999px;">Verify my identity &rarr;</a>
                </td>
              </tr>
            </table>
            {until}
            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 24px;">
              <tr>
{step(1, "Your ID", "Take a photo of your ID document")}
{step(2, "Face check", "A quick selfie, turning your head")}
{step(3, "Done", f"{biz} gets the result")}
              </tr>
            </table>
            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 24px;background:{PAPER};border-radius:10px;">
              <tr><td style="padding:14px 18px 6px;font-family:{TEXT_FONT};font-size:13px;font-weight:700;color:{INK};">Have these ready</td></tr>
              <tr><td style="padding:0 18px 14px;">
                <table role="presentation" cellpadding="0" cellspacing="0" border="0">
{need("Your passport, national ID or driving licence")}
{need("A phone or computer with a camera")}
{need("A well-lit place")}
                </table>
              </td></tr>
            </table>
            <p style="margin:0 0 8px;font-family:{TEXT_FONT};font-size:13px;line-height:20px;color:{MUTED};">If the button does not work, copy this address into your browser:</p>
            <p style="margin:0 0 24px;font-family:{TEXT_FONT};font-size:13px;line-height:20px;word-break:break-all;"><a href="{href}" target="_blank" style="color:{EVERGREEN};text-decoration:underline;">{escape(link)}</a></p>
            <hr style="border:0;border-top:1px solid {LINE};margin:0 0 18px;">
            <p style="margin:0;font-family:{TEXT_FONT};font-size:13px;line-height:20px;color:{MUTED};">
              The link is personal to you: please do not share it. Your photos are sent securely and used only to
              verify your identity for {biz}. Questions? Reply to this email to reach {biz}.
            </p>"""

    footer = f"""            Sent by {biz} through Zener ID · Identity verification<br>
            You received this because {biz} asked to verify your identity."""

    text = "\n".join(
        [
            greeting,
            "",
            f"{business} asks you to confirm your identity. It is a short check you do online, from your phone or computer, and takes about 3 minutes.",
            *(["", note.strip(), f"- {business}"] if note and note.strip() else []),
            "",
            "Verify my identity:",
            link,
            *(["", f"The link works until {expires}."] if expires else []),
            "",
            "Have these ready:",
            "- Your passport, national ID or driving licence",
            "- A phone or computer with a camera",
            "- A well-lit place",
            "",
            f"The link is personal to you: please do not share it. Questions? Reply to this email to reach {business}.",
            "",
            f"Sent by {business} through Zener ID",
        ]
    )

    return Email(
        subject=f"{business}: please verify your identity",
        text=text,
        html=_layout(
            preheader=f"{business} asks you to confirm your identity. It takes about 3 minutes.",
            content=content,
            footer=footer,
            has_logo=bool(images),
        ),
        images=images,
    )
