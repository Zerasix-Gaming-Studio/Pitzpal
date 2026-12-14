import logging
import smtplib
from typing import TYPE_CHECKING

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import signing
from django.core.mail import EmailMessage, mailers
from django.db import transaction
from django.urls import reverse

if TYPE_CHECKING:
    from django.contrib.auth.forms import UserCreationForm
    from django.http import HttpRequest
    from django.contrib.auth.models import AbstractUser


logger = logging.getLogger(__name__)
EMAIL_VERIFICATION_SALT = "home.email-verification"
EMAIL_VERIFICATION_MAX_AGE = 60 * 60 * 24


class EmailDeliveryError(Exception):
    """Raised when an account verification email cannot be delivered."""


def _send_verification_email(user: "AbstractUser", request: "HttpRequest") -> None:
    token = signing.dumps(user.pk, salt=EMAIL_VERIFICATION_SALT)
    verification_url = request.build_absolute_uri(
        reverse("home:verify_email", kwargs={"token": token})
    )
    message = (
        "Verify your Pitzpal account by opening this link within 24 hours:\n\n"
        f"{verification_url}\n"
    )

    try:
        email = EmailMessage(
            subject="Verify your Pitzpal account",
            body=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[user.email],
            connection=mailers["default"],
        )
        sent = email.send()
    except (OSError, smtplib.SMTPException) as exc:
        logger.error(
            "Could not send an account verification email (%s)",
            type(exc).__name__,
        )
        raise EmailDeliveryError from exc

    if sent != 1:
        logger.error("Account verification email was not accepted by the email backend")
        raise EmailDeliveryError


@transaction.atomic
def register_pending_user(
    form: "UserCreationForm",
    request: "HttpRequest",
) -> bool:
    user_model = get_user_model()
    email = form.cleaned_data["email"].strip()

    if user_model.objects.filter(email__iexact=email).exists():
        return False

    user = form.save(commit=False)
    user.email = email
    user.is_active = False
    user.save()
    _send_verification_email(user, request)
    return True


def verify_user_email(token: str) -> bool:
    try:
        user_id = signing.loads(
            token,
            salt=EMAIL_VERIFICATION_SALT,
            max_age=EMAIL_VERIFICATION_MAX_AGE,
        )
    except signing.BadSignature:
        return False

    user_model = get_user_model()
    try:
        user = user_model.objects.get(pk=user_id)
    except (user_model.DoesNotExist, TypeError, ValueError):
        return False

    if not user.is_active:
        user.is_active = True
        user.save(update_fields=["is_active"])
    return True
