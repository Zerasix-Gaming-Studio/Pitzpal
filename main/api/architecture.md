# API Application Architecture

`api` is the Django app boundary for versioned JSON routes. It is registered
with the name `api` and mounted under `/api/` by the project URL configuration.
`api.__version__` identifies the package version, while the URL namespace
`v1` identifies the public API contract version.

## Modules

| Module | Responsibility |
| --- | --- |
| `apps.py` | Django app configuration |
| `urls.py` | Includes versioned API URL configurations |
| `v1/urls.py` | API v1 routes, delegated to implementations in `home.views` |
| `models.py` | API app persistence models; currently none |
| `admin.py` | Optional Django admin registrations |
| `tests.py` | App tests; currently a scaffold |
| `migrations/` | Schema migration history |

## API v1 routes

| Method and path | Behavior |
| --- | --- |
| `GET /api/v1/csrf` | Issues a CSRF token for same-origin API clients |
| `POST /api/v1/signup` | Validates signup data, throttles attempts, and emails a verification link |
| `POST /api/v1/signin` | Authenticates an active user and starts a Django session |

Signup and sign-in implementation lives in `home.views` and shared account
operations live in `home.services`; API routes must remain adapters rather than
duplicating account logic. API sign-in uses Django session cookies and CSRF,
not bearer tokens.

## Extension boundaries

- Keep URL declarations limited to routing and namespacing.
- Require CSRF for state-changing API requests and use generic authentication
  failures to avoid account enumeration.
- Preserve signup throttling and email verification; production deployments
  must configure a shared cache backend for effective multi-process throttling.
- Add API changes under a new version namespace when changing a published
  contract incompatibly.
- Add tests for behavior and security boundaries as endpoints are introduced.
