# Django Project Package

The `main` Python package configures the Django project named `main`. It is the
framework composition root: it selects project settings, exposes server
entrypoints, and maps top-level URLs to Django apps.

## Modules

| Module | Responsibility |
| --- | --- |
| `settings.py` | Django project configuration, including PostgreSQL connection settings from environment variables |
| `urls.py` | Root URL routing for Django admin, the versioned API, and home pages |
| `asgi.py` | ASGI application entry point |
| `wsgi.py` | WSGI application entry point |
| `__init__.py` | Marks this directory as a Python package |

## Boundaries

- Keep project-wide framework configuration in this package.
- PostgreSQL is the configured database backend. Connection values come from
  `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and
  `POSTGRES_PORT`; defaults are intended for local development.
- Keep feature behavior in its Django app or domain layer, not in settings or
  the root URL configuration.
- Keep `urls.py` declarative: route to app URL configurations rather than
  accumulating endpoint logic here.
- ASGI and WSGI are deployment adapters and should remain thin.
- Avoid circular imports between the project package and apps. Use Django's
  supported settings and app-registration mechanisms rather than importing
  application internals into configuration modules.

The project package wires the `api` and `home` apps. API v1 routes are mounted
under `/api/v1/`; the `api` URL configuration delegates account operations to
the `home` app. See [the API architecture](../api/architecture.md) and
[the home architecture](../home/architecture.md) for their contracts.
