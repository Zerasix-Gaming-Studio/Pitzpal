# Home Application Architecture

The `home` app owns the HTML pages and account operations. It implements
signup, email verification, and sign-in; API v1 delegates its account routes
here so the HTML and JSON interfaces share the same validation and account
rules.

## Modules

| Module | Responsibility |
| --- | --- |
| `urls.py` | HTML page and account routes |
| `views.py` | HTML handlers and JSON API handlers |
| `forms.py` | Django signup and sign-in validation |
| `services.py` | Pending user creation and signed email verification |
| `security.py` | Hashed cache keys and authentication rate limits |
| `templates/home/` | Public, account, and authenticated page templates |
| `static/home/` | Pitzpal branding and page styles |
| `tests.py` | Account flow and security behavior tests |

## Account lifecycle

1. Signup validates username, email, and a password using Django's configured
   password validators.
2. The account is created inactive. The app sends a signed verification link
   that expires after 24 hours; the token is not returned by the API.
3. Opening a valid link activates the account. Only active accounts can sign
   in.
4. HTML and API sign-in use Django authentication and session handling. Signout
   is an authenticated, CSRF-protected POST.

API sign-in establishes a same-origin Django session and requires CSRF. API
clients first request `/api/v1/csrf` and submit the returned token on
state-changing requests. No bearer-token or cross-origin authentication
contract is currently provided.

## Abuse controls

Signup attempts are limited to five per IP and three per normalized email per
hour. Sign-in attempts are limited to ten per IP per 15 minutes. Rate-limit
identities are hashed before being used as cache keys. The default local-memory
cache is for development only; production requires a shared Redis cache so
limits apply across application processes. Configure it through
`DJANGO_CACHE_BACKEND` and `DJANGO_CACHE_LOCATION`. Ensure proxy IP forwarding
is trusted and sanitized. The app uses `REMOTE_ADDR` and does not trust
arbitrary `X-Forwarded-For` values.

The authenticated Home, Games, Statistics, and About Us pages require a
verified, signed-in user. Public landing, signup, sign-in, and verification
pages do not expose account data.
