# Coding Guidelines

These guidelines apply to the Python and Django code in this repository. They
are intended to keep the early scaffold easy to extend without imposing
unneeded layers or dependencies.

## Design principles

Apply SOLID principles pragmatically:

- **Single responsibility:** Give a module or class one cohesive reason to
  change. Keep HTTP handling, game rules, and persistence concerns distinct.
- **Open/closed:** When a real ruleset variation appears, prefer adding a
  focused rule policy or implementation over adding branches throughout
  unrelated code. Do not build extension frameworks for hypothetical variants.
- **Liskov substitution:** Implementations of a shared rules or service
  contract must honor the same preconditions, postconditions, and error
  behavior. Prefer simple composition unless substitutable implementations are
  genuinely useful.
- **Interface segregation:** Keep interfaces small and specific to the caller's
  needs; avoid broad service objects that combine unrelated game and web
  operations.
- **Dependency inversion:** Keep domain rules independent of Django and
  infrastructure. Framework-facing code should call inward through clear
  functions or small interfaces, not make domain behavior depend on requests,
  database connections, or global settings.

Use the simplest design that expresses the current requirements. Avoid
duplication when it obscures the actual differences between regional game
rules; prefer explicit, readable rule behavior over clever generic machinery.

## Python

- Follow standard Python conventions (PEP 8), use descriptive names, and keep
  functions focused.
- Add type annotations to new or substantially changed public functions and
  domain interfaces where they make inputs and outputs clearer.
- Raise or return explicit errors for invalid states. Do not silently substitute
  defaults for invalid input or hide failures with broad exception handling.
- Keep modules small and imports acyclic; avoid mutable module-level state.
- Do not commit credentials, secret keys, production data, or local virtual
  environments.

## Django

- Follow Django conventions for app boundaries, URL configuration, models,
  migrations, and management commands.
- Keep views thin. Validate request data at the boundary, delegate meaningful
  behavior to application/domain functions, and return intentional HTTP status
  codes and response shapes.
- Keep URL configuration declarative; do not put business logic in URL
  patterns.
- Use Django's ORM parameterization and validation facilities. Do not build SQL
  by concatenating untrusted input.
- Read secrets and environment-specific configuration from the deployment
  environment; never hardcode production secrets in settings or source.
- PostgreSQL is the application database. Use the `POSTGRES_*` environment
  variables documented in `main/architecture.md` for connection settings.
- Commit migrations whenever model changes require them, and review generated
  migrations before committing.
- Do not add a framework or package (for example, an API or serialization
  framework) without a concrete requirement and an update to the dependency
  manifest.

## Security

- Use Django's built-in authentication, password hashing, forms, and configured
  password validators. Never store or log plaintext passwords, session IDs,
  verification tokens, or credentials.
- Keep new accounts inactive until email ownership is verified. Verification
  tokens must be signed, time-limited, delivered out of band, and never returned
  in an API response.
- Require CSRF protection for browser session authentication and every
  state-changing HTML or API request. Rotate sessions through Django's login
  function; use POST for logout.
- Rate-limit signup and authentication attempts using Django's cache framework.
  Production and multi-process deployments must use a shared cache; local
  process memory is not a distributed abuse control.
- Do not trust client-supplied forwarding headers for identity or scheme unless
  a trusted proxy is configured to overwrite them. Avoid account enumeration
  through signup and authentication responses.
- Use HTTPS in production, secure and HTTP-only session cookies, appropriate
  SameSite settings, and explicit production secret/host configuration. Enable
  redirects and HSTS only when the TLS/proxy deployment is configured to
  support them.
- Validate all external input at its boundary, use ORM parameters, and return
  generic errors for authentication failures. Log operational failures without
  including passwords, tokens, or unnecessary personal data.

## Game rules and domain logic

- Express each ruleset's behavior explicitly, including setup, turns, captures,
  terminal conditions, and any round progression that applies.
- Keep rules logic deterministic where possible and test it without requiring
  HTTP requests or a database.
- Make variant-specific differences visible in code and tests. Share
  implementation only when behavior is genuinely shared.
- Avoid encoding game rules in templates, views, database signals, or admin
  hooks.

## Tests and verification

- Add focused tests with each behavior change. Cover normal behavior, invalid
  input, boundary cases, and relevant ruleset differences.
- Use Django's test framework for project and HTTP integration behavior; test
  domain rules directly where possible.
- Run the relevant tests and `python manage.py check` from the `main/`
  directory before submitting changes.
- Keep tests deterministic and independent of external services unless a test
  explicitly exercises an integration boundary.

## Dependencies and documentation

- Declare direct dependencies and the required Python version in `main/Pipfile`.
  Commit the generated `main/Pipfile.lock` and update both through Pipenv so
  local development and automation use the same resolved versions. The
  repository's Dependabot configuration checks Python dependencies in `main/`.
- Install the locked environment with `pipenv sync` and run project commands
  with `pipenv run` from `main/`.
- Document architectural changes in the relevant `architecture.md` and update
  examples or operational instructions when behavior changes.
- Keep documentation factual: distinguish implemented behavior from planned
  extension points.
