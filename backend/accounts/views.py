import logging
import smtplib

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from .forms import EmailForm, ProfileForm, RegistrationForm
from .models import Profile


logger = logging.getLogger(__name__)


def send_verification_email(request, user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    verification_url = request.build_absolute_uri(
        reverse("verify_email", kwargs={"uidb64": uid, "token": token})
    )
    send_mail(
        "Verify your TaskFlow email",
        f"Hello {user.username},\n\nVerify your email address to activate your TaskFlow account:\n\n"
        f"{verification_url}\n\nIf you did not create this account, you can ignore this email.",
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=False,
    )


def register(request):
    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            try:
                send_verification_email(request, user)
            except (smtplib.SMTPException, OSError):
                logger.exception("Unable to send verification email for user %s", user.pk)
                form.add_error(
                    None,
                    "Your account was created, but the verification email could not be sent. "
                    "Please try resending it.",
                )
            else:
                return render(request, "register.html", {"form": form, "email_sent": True})
    else:
        form = RegistrationForm()
    return render(request, "register.html", {"form": form})


def verify_email(request, uidb64, token):
    user_model = get_user_model()
    try:
        user_id = force_str(urlsafe_base64_decode(uidb64))
        user = user_model.objects.get(pk=user_id, is_active=False)
    except (TypeError, ValueError, OverflowError, user_model.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        user.is_active = True
        user.save(update_fields=["is_active"])
        return render(request, "email_verified.html")

    return render(request, "email_verification_invalid.html", status=400)


def resend_verification(request):
    if request.method == "POST":
        form = EmailForm(request.POST)
        if form.is_valid():
            user = get_user_model().objects.filter(
                email__iexact=form.cleaned_data["email"],
                is_active=False,
            ).first()
            if user:
                try:
                    send_verification_email(request, user)
                except (smtplib.SMTPException, OSError):
                    logger.exception("Unable to resend verification email for user %s", user.pk)
                    form.add_error(
                        None,
                        "The verification email could not be sent. Please try again later.",
                    )
                else:
                    return render(request, "resend_verification.html", {"form": form, "sent": True})
            else:
                return render(request, "resend_verification.html", {"form": form, "sent": True})
    else:
        form = EmailForm()
    return render(request, "resend_verification.html", {"form": form})


@login_required
def profile(request):
    obj, _ = Profile.objects.get_or_create(user=request.user)
    old = obj.photo.name
    form = ProfileForm(request.POST or None, request.FILES or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        if old and old != obj.photo.name:
            obj.photo.storage.delete(old)
        return redirect("profile")
    return render(request, "profile.html", {"form": form, "has_photo": bool(old)})


@login_required
def profile_photo(request):
    obj = Profile.objects.filter(user=request.user).first()
    if not obj or not obj.photo:
        raise Http404
    response = FileResponse(obj.photo.open("rb"))
    response["Cache-Control"] = "private, no-store"
    return response
