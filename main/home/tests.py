import json
from urllib.parse import urlsplit

from django.core import mail
from django.core.cache import cache
from django.contrib.auth import get_user_model
from django.http import HttpResponse
from django.test import Client, TestCase, override_settings


@override_settings(
    MAILERS={
        "default": {
            "BACKEND": "django.core.mail.backends.locmem.EmailBackend",
        }
    },
    CSRF_COOKIE_SECURE=False,
    SESSION_COOKIE_SECURE=False,
)
class AccountFlowTests(TestCase):
    def setUp(self) -> None:
        cache.clear()

    def api_post(self, path: str, payload: dict[str, object]) -> HttpResponse:
        csrf_response = self.client.get("/api/v1/csrf")
        return self.client.post(
            path,
            data=json.dumps(payload),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf_response.json()["csrfToken"],
        )

    def signup_payload(self) -> dict[str, str]:
        return {
            "username": "pitplayer",
            "email": "player@example.com",
            "password": "Secure-game-Password!42",
            "password_confirm": "Secure-game-Password!42",
        }

    def test_api_signup_creates_inactive_user_and_emails_verification(self) -> None:
        response = self.api_post("/api/v1/signup", self.signup_payload())

        self.assertEqual(response.status_code, 202)
        user = get_user_model().objects.get(username="pitplayer")
        self.assertFalse(user.is_active)
        self.assertTrue(user.check_password("Secure-game-Password!42"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertNotIn("token", response.json())

    def test_api_signup_with_existing_email_has_generic_response(self) -> None:
        first_response = self.api_post("/api/v1/signup", self.signup_payload())
        duplicate_payload = self.signup_payload()
        duplicate_payload["username"] = "anotherplayer"
        duplicate_response = self.api_post("/api/v1/signup", duplicate_payload)

        self.assertEqual(first_response.status_code, 202)
        self.assertEqual(duplicate_response.status_code, 202)
        self.assertEqual(first_response.json(), duplicate_response.json())
        user_count = get_user_model().objects.filter(
            email__iexact="player@example.com"
        ).count()
        self.assertEqual(user_count, 1)
        self.assertEqual(len(mail.outbox), 1)

    def test_unverified_user_cannot_sign_in_through_api(self) -> None:
        self.api_post("/api/v1/signup", self.signup_payload())

        response = self.api_post(
            "/api/v1/signin",
            {"username": "pitplayer", "password": "Secure-game-Password!42"},
        )

        self.assertEqual(response.status_code, 401)

    def test_email_verification_activates_user_and_allows_api_signin(self) -> None:
        self.api_post("/api/v1/signup", self.signup_payload())
        verification_url = next(
            line for line in mail.outbox[0].body.splitlines() if line.startswith("http")
        )
        verification_path = urlsplit(verification_url).path

        verification_response = self.client.get(verification_path)
        self.assertEqual(verification_response.status_code, 302)
        self.assertTrue(get_user_model().objects.get(username="pitplayer").is_active)

        response = self.api_post(
            "/api/v1/signin",
            {"username": "pitplayer", "password": "Secure-game-Password!42"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("sessionid", self.client.cookies)
        self.assertIn("csrfToken", response.json())

    def test_html_signup_and_signin_render_brand_and_authenticated_navigation(self) -> None:
        signup_page = self.client.get("/signup/")
        self.assertContains(signup_page, "/static/home/pitzpal_logo.png")

        response = self.client.post(
            "/signup/",
            {
                "username": "htmlplayer",
                "email": "htmlplayer@example.com",
                "password1": "Secure-game-Password!42",
                "password2": "Secure-game-Password!42",
            },
        )
        self.assertEqual(response.status_code, 202)
        verification_url = next(
            line for line in mail.outbox[0].body.splitlines() if line.startswith("http")
        )
        self.client.get(urlsplit(verification_url).path)

        response = self.client.post(
            "/signin/",
            {"username": "htmlplayer", "password": "Secure-game-Password!42"},
        )
        self.assertEqual(response.status_code, 302)
        response = self.client.get("/home/")
        self.assertEqual(response.status_code, 200)
        for label in ("Home", "Games", "Statistics", "About Us", "htmlplayer"):
            self.assertContains(response, label)
        self.assertContains(response, "/static/home/pitzpal_logo.png")

    def test_api_signup_requires_csrf(self) -> None:
        client = Client(enforce_csrf_checks=True)
        response = client.post(
            "/api/v1/signup",
            data=json.dumps(self.signup_payload()),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(get_user_model().objects.exists())

        csrf_response = client.get("/api/v1/csrf")
        response = client.post(
            "/api/v1/signup",
            data=json.dumps(self.signup_payload()),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf_response.json()["csrfToken"],
        )
        self.assertEqual(response.status_code, 202)

    def test_api_signup_throttles_repeated_requests_from_one_ip(self) -> None:
        for _ in range(5):
            response = self.api_post("/api/v1/signup", {})
            self.assertEqual(response.status_code, 400)

        response = self.api_post("/api/v1/signup", {})

        self.assertEqual(response.status_code, 429)
        self.assertEqual(response["Retry-After"], "3600")

    def test_protected_pages_redirect_anonymous_visitors(self) -> None:
        response = self.client.get("/games/")

        self.assertEqual(response.status_code, 302)
        self.assertIn("/signin/", response["Location"])
