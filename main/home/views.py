import json

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from .forms import SigninForm, SignupForm
from .security import rate_limit_exceeded
from .services import EmailDeliveryError, register_pending_user, verify_user_email

SIGNUP_IP_LIMIT = 5
SIGNUP_EMAIL_LIMIT = 3
SIGNUP_LIMIT_PERIOD = 60 * 60
SIGNIN_IP_LIMIT = 10
SIGNIN_LIMIT_PERIOD = 15 * 60
MAX_JSON_REQUEST_BYTES = 8 * 1024


def _client_ip(request: HttpRequest) -> str:
    return request.META.get("REMOTE_ADDR") or "unknown"


def _read_json(request: HttpRequest) -> tuple[dict | None, JsonResponse | None]:
    if request.content_type != "application/json":
        return None, JsonResponse({"detail": "Send a JSON request."}, status=415)

    try:
        content_length = int(request.META.get("CONTENT_LENGTH") or "0")
    except ValueError:
        return None, JsonResponse({"detail": "Invalid request."}, status=400)

    if content_length > MAX_JSON_REQUEST_BYTES:
        return None, JsonResponse({"detail": "Request is too large."}, status=413)

    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None, JsonResponse({"detail": "Invalid JSON."}, status=400)

    if not isinstance(payload, dict):
        return None, JsonResponse({"detail": "A JSON object is required."}, status=400)
    return payload, None


def _rate_limited_response(period: int) -> JsonResponse:
    response = JsonResponse({"detail": "Too many attempts. Try again later."}, status=429)
    response["Retry-After"] = str(period)
    return response


@require_GET
@ensure_csrf_cookie
@never_cache
def api_csrf(request: HttpRequest) -> JsonResponse:
    return JsonResponse({"csrfToken": get_token(request)})


@require_POST
@csrf_protect
@never_cache
def api_signup(request: HttpRequest) -> JsonResponse:
    if rate_limit_exceeded(
        "signup-ip",
        _client_ip(request),
        SIGNUP_IP_LIMIT,
        SIGNUP_LIMIT_PERIOD,
    ):
        return _rate_limited_response(SIGNUP_LIMIT_PERIOD)

    payload, error = _read_json(request)
    if error is not None:
        return error

    form = SignupForm(
        {
            "username": payload.get("username"),
            "email": payload.get("email"),
            "password1": payload.get("password"),
            "password2": payload.get("password_confirm"),
        }
    )
    if not form.is_valid():
        return JsonResponse({"detail": "The signup details are invalid."}, status=400)

    email = form.cleaned_data["email"].strip().casefold()
    if rate_limit_exceeded(
        "signup-email",
        email,
        SIGNUP_EMAIL_LIMIT,
        SIGNUP_LIMIT_PERIOD,
    ):
        return _rate_limited_response(SIGNUP_LIMIT_PERIOD)

    try:
        register_pending_user(form, request)
    except EmailDeliveryError:
        return JsonResponse(
            {"detail": "Verification email could not be sent. Please try again later."},
            status=503,
        )

    return JsonResponse(
        {"detail": "If these details can be registered, a verification email has been sent."},
        status=202,
    )


@require_POST
@csrf_protect
@never_cache
def api_signin(request: HttpRequest) -> JsonResponse:
    if rate_limit_exceeded(
        "signin-ip",
        _client_ip(request),
        SIGNIN_IP_LIMIT,
        SIGNIN_LIMIT_PERIOD,
    ):
        return _rate_limited_response(SIGNIN_LIMIT_PERIOD)

    payload, error = _read_json(request)
    if error is not None:
        return error

    username = payload.get("username")
    password = payload.get("password")
    if not isinstance(username, str) or not isinstance(password, str):
        return JsonResponse({"detail": "The credentials are invalid."}, status=400)

    user = authenticate(request, username=username, password=password)
    if user is None:
        return JsonResponse({"detail": "Invalid username or password."}, status=401)

    login(request, user)
    return JsonResponse({"detail": "Signed in.", "csrfToken": get_token(request)})


def landing(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("home:dashboard")
    return render(request, "home/landing.html")


@login_required
def dashboard(request: HttpRequest) -> HttpResponse:
    return render(
        request,
        "home/page.html",
        {"title": "Home", "description": "Welcome to Pitzpal.", "active_tab": "dashboard"},
    )


@login_required
def games(request: HttpRequest) -> HttpResponse:
    return render(
        request,
        "home/page.html",
        {"title": "Games", "description": "Your games will appear here.", "active_tab": "games"},
    )


@login_required
def statistics(request: HttpRequest) -> HttpResponse:
    return render(
        request,
        "home/page.html",
        {
            "title": "Statistics",
            "description": "Your game statistics will appear here.",
            "active_tab": "statistics",
        },
    )


@login_required
def about_us(request: HttpRequest) -> HttpResponse:
    return render(
        request,
        "home/page.html",
        {
            "title": "About Us",
            "description": "Pitzpal celebrates regional Mancala traditions.",
            "active_tab": "about_us",
        },
    )


@never_cache
def signup(request: HttpRequest) -> HttpResponse:
    form = SignupForm(request.POST or None)
    if request.method == "POST":
        if rate_limit_exceeded(
            "signup-ip",
            _client_ip(request),
            SIGNUP_IP_LIMIT,
            SIGNUP_LIMIT_PERIOD,
        ):
            response = render(
                request,
                "home/signup.html",
                {"form": form, "rate_limited": True},
                status=429,
            )
            response["Retry-After"] = str(SIGNUP_LIMIT_PERIOD)
            return response

        if form.is_valid():
            email = form.cleaned_data["email"].strip().casefold()
            if rate_limit_exceeded(
                "signup-email",
                email,
                SIGNUP_EMAIL_LIMIT,
                SIGNUP_LIMIT_PERIOD,
            ):
                response = render(
                    request,
                    "home/signup.html",
                    {"form": form, "rate_limited": True},
                    status=429,
                )
                response["Retry-After"] = str(SIGNUP_LIMIT_PERIOD)
                return response

            try:
                register_pending_user(form, request)
            except EmailDeliveryError:
                return render(
                    request,
                    "home/signup.html",
                    {"form": form, "email_error": True},
                    status=503,
                )
            return render(request, "home/signup_sent.html", status=202)

    return render(request, "home/signup.html", {"form": form})


@never_cache
def signin(request: HttpRequest) -> HttpResponse:
    form = SigninForm(request, data=request.POST or None)
    next_url = request.POST.get("next") or request.GET.get("next", "")

    if request.method == "POST":
        if rate_limit_exceeded(
            "signin-ip",
            _client_ip(request),
            SIGNIN_IP_LIMIT,
            SIGNIN_LIMIT_PERIOD,
        ):
            response = render(
                request,
                "home/signin.html",
                {"form": form, "next": next_url, "rate_limited": True},
                status=429,
            )
            response["Retry-After"] = str(SIGNIN_LIMIT_PERIOD)
            return response

        if form.is_valid():
            user = form.get_user()
            login(request, user)
            if url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect(reverse(settings.LOGIN_REDIRECT_URL))

    return render(request, "home/signin.html", {"form": form, "next": next_url})


@login_required
@require_POST
def signout(request: HttpRequest) -> HttpResponse:
    logout(request)
    return redirect("home:landing")


@require_GET
def verify_email(request: HttpRequest, token: str) -> HttpResponse:
    if verify_user_email(token):
        messages.success(request, "Your email is verified. You can now sign in.")
        return redirect("home:signin")

    return render(request, "home/verification_invalid.html", status=400)
