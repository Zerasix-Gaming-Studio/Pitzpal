# Django Source Architecture

The `main/` directory contains the Django application source. It is the
repository's Python project root and contains the management entry point, the
Django project package, and the `api` app.

## Components

| Path | Responsibility |
| --- | --- |
| `manage.py` | Starts Django management commands using `main.settings` |
| `main/` | Project configuration and web-server entry points |
| `api/` | Versioned JSON API routing |
| `home/` | HTML pages and the shared account/signup implementation |

The project package wires the apps together; app behavior belongs in the
relevant app. For the current route setup and project entry points, see
[the project package architecture](main/architecture.md). For the API app's
versioned routes, see [the API architecture](api/architecture.md). For account
flows and HTML pages, see [the home architecture](home/architecture.md).

## Dependency direction

Project configuration may register and route to apps. Apps should not import
project URL configuration or depend on one another's internal implementation.
When game behavior is introduced, keep it independent of Django's HTTP layer so
it can be tested without constructing requests.

## Development

Use Python 3.14 and install the exact locked dependency set from this directory:

```sh
pipenv sync
pipenv run python manage.py check
pipenv run python manage.py test
```

`Pipfile` declares direct dependencies and the Python version; commit
`Pipfile.lock` so developers and automation resolve the same package versions.
Update dependencies through Pipenv and commit both files together.

The configured database is PostgreSQL. Provide `POSTGRES_DB`,
`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and `POSTGRES_PORT` in
the environment to connect to your PostgreSQL instance. Defaults are
`pitzpal`, `pitzpal`, an empty password, `localhost`, and `5432`, respectively.
The PostgreSQL server must be installed and running separately.

For local development set `DJANGO_DEBUG=true`; Django will generate a
process-local secret key and send verification email to the console. For
production, set `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, and the `EMAIL_*`
settings for an SMTP server. Production must use HTTPS and a shared Redis cache
for rate limits. Configure
`DJANGO_SECURE_SSL_REDIRECT` and `DJANGO_SECURE_HSTS_SECONDS` to match the
trusted HTTPS proxy/deployment setup. With `DJANGO_DEBUG=false`, HTTPS redirect
is enabled and HSTS defaults to one year; only deploy behind correctly
configured HTTPS, or explicitly override these settings for the deployment.
Enable `DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS` only when every subdomain uses
HTTPS; enable `DJANGO_SECURE_HSTS_PRELOAD` only when opting into browser
preloading is intentional.
Set `EMAIL_TIMEOUT` to bound SMTP
connection time and run `collectstatic` during deployment to publish the logo
and styles. Set `DJANGO_CACHE_BACKEND=django.core.cache.backends.redis.RedisCache`
and `DJANGO_CACHE_LOCATION` to a protected Redis URL (use TLS and credentials
for a remote service). Production startup fails if a shared cache backend is
not configured.

The versioned API exposes `/api/v1/csrf`, `/api/v1/signup`, and
`/api/v1/signin`. Signup accepts JSON `username`, `email`, `password`, and
`password_confirm` fields; sign-in accepts `username` and `password`. API POST
requests require a CSRF token from the CSRF endpoint and establish a Django
session on successful sign-in.
