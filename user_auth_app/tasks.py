from email.message import MIMEPart
from pathlib import Path

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string


LOGO_PATH = Path(__file__).resolve().parent / "static" / "user_auth_app" / "logo.png"
LOGO_CID = "videoflix_logo"


def build_logo_part():
    """Create the inline logo image part, or None if the logo file is missing.

    Returns:
        A MIMEPart with the PNG logo and a Content-ID, or None.
    """
    if not LOGO_PATH.exists():
        return None
    logo = MIMEPart()
    logo.set_content(
        LOGO_PATH.read_bytes(),
        maintype="image",
        subtype="png",
        disposition="inline",
        cid=f"<{LOGO_CID}>",
    )
    return logo


def send_html_mail(subject, text_content, template_name, context, recipient):
    """Render an HTML template and send it with the inline logo attached.

    Args:
        subject: The email subject.
        text_content: Plain text fallback of the email.
        template_name: The HTML template to render.
        context: The template context (without the logo).
        recipient: The recipient email address.
    """
    logo = build_logo_part()
   
    context["logo_url"] = f"cid:{LOGO_CID}" if logo else None
    html_content = render_to_string(template_name, context)

    message = EmailMultiAlternatives(
        subject,
        text_content,
        settings.DEFAULT_FROM_EMAIL,
        [recipient],
    )
    message.attach_alternative(html_content, "text/html")
    if logo:
        message.attach(logo)
    message.send(fail_silently=False)


def send_activation_mail(uidb64, token, mail):
    """Render and send the account activation email (runs in the RQ worker).

    Args:
        uidb64: The base64 encoded user id.
        token: The activation token.
        mail: The recipient email address.
    """
    activation_link = (
        f"{settings.FRONTEND_URL}/pages/auth/activate.html?uid={uidb64}&token={token}"
    )
    context = {
        "activation_link": activation_link,
        "user_name": mail.split("@")[0],
    }
    send_html_mail(
        "Confirm your email",
        f"Click the link to activate your account: {activation_link}",
        "activation_email.html",
        context,
        mail,
    )


def send_reset_password_mail(uidb64, token, mail):
    """Render and send the password reset email (runs in the RQ worker).

    Args:
        uidb64: The base64 encoded user id.
        token: The password reset token.
        mail: The recipient email address.
    """
    reset_link = f"{settings.FRONTEND_URL}/pages/auth/confirm_password.html?uid={uidb64}&token={token}"
    context = {
        "reset_link": reset_link,
        "user_name": mail.split("@")[0],
    }
    send_html_mail(
        "Reset your password",
        f"Click the link to reset your password: {reset_link}",
        "reset_password.html",
        context,
        mail,
    )
