# Repository Architecture

## Current state

Pitzpal is an early-stage Django application for digitizing regional Mancala
games. The repository currently contains the Django project configuration and
an `api` application scaffold. The game rules, persistence model, and API
endpoints have not been implemented yet; the architecture below distinguishes
those future responsibilities from the current code.

## Repository map

| Path | Responsibility |
| --- | --- |
| `README.md` | Product purpose and the game traditions in scope |
| `main/Pipfile` and `main/Pipfile.lock` | Python version and reproducible dependency set |
| `main/manage.py` | Django management command entry point |
| `main/main/` | Django project settings, root URL routing, and server entry points |
| `main/api/` | Versioned JSON API routes |
| `main/home/` | HTML pages, account views, signup and sign-in implementation |
| `.github/` | Repository automation configuration |

See the [Django source overview](main/architecture.md), the [project package
architecture](main/main/architecture.md), the [API application
architecture](main/api/architecture.md), and the [home application
architecture](main/home/architecture.md) for component details. Follow the
[coding guidelines](CODING_GUIDELINES.md) when changing the code.

## Runtime shape

The current request and process wiring is:

```text
HTTP request
  -> Django ASGI or WSGI entry point
  -> main.settings
  -> main.urls
      -> /admin/  -> Django admin
      -> /api/v1/ -> api.v1.urls -> home account API views
      -> /        -> home.urls -> HTML views and templates
```

`main/manage.py` provides the command-line entry point for Django management
tasks. ASGI and WSGI use the same project settings and URL configuration.
The API router delegates signup and sign-in behavior to the `home` app, which
also serves the HTML account flow.

## Architectural boundaries

- The project package (`main.main`) owns framework configuration and wiring.
- Django apps own cohesive application capabilities and their Django-specific
  adapters, such as URL patterns, views, models, and admin registration.
- Game rules should be implemented as explicit domain logic, separate from HTTP
  handling and framework configuration. Views should translate validated
  requests into application operations rather than implement game rules.
- Persistence should represent application state, not become the only place
  where game rules can be understood or tested.
- Keep dependencies directed toward the domain: framework-facing code may call
  application/domain code; domain rules should not depend on Django request,
  response, or settings objects.
- Add abstractions when a real variation or change boundary requires them.
  Avoid creating speculative layers before there is behavior for them to own.

## Growth path

When features are added, keep each game variant's rules explicit and testable.
Share behavior only where the rules genuinely match, and represent meaningful
differences as small policies or rule implementations rather than conditionals
spread across views. Introduce persistence and API contracts alongside the
features that need them, with migrations and tests committed with those
changes.
