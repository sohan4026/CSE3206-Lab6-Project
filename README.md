# Campus Event Management System (CEMS) - RUET CSE 3206git status

CSE 3206 Software Engineering Sessional, Lab 6, RUET.
A Flask + SQLite web app where students discover and register for campus events,
organizers create and manage them, and admins approve and monitor everything.

## Modules
| # | Module | Main files |
|---|--------|-----------|
| 1 | Authentication and registration (roles: student, organizer, admin) | `services/auth_service.py`, `blueprints/auth.py` |
| 2 | Event management (create, edit, cancel, search, admin approval) | `services/event_service.py`, `blueprints/events.py` |
| 3 | Event registration and booking (capacity, waiting list, auto-promotion) | `services/registration_service.py`, `blueprints/registrations.py` |
| 4 | Participant management (list, check-in, CSV export) | `services/participant_service.py`, `blueprints/participants.py` |
| 5 | Notification system (in-app + simulated email) | `services/notification_service.py`, `patterns/` |
| 6 | Admin dashboard (statistics, pending approvals) | `services/admin_service.py`, `blueprints/admin.py` |

## Architecture
`Browser -> Blueprints (HTTP) -> Services (business rules) -> Repositories (SQL) -> SQLite`
`app/container.py` wires every object once (dependency injection), so tests can swap any layer for a mock.

## Design patterns
| Pattern | Category | File |
|---------|----------|------|
| Factory Method | Creational | `app/patterns/notification_factory.py` |
| Adapter | Structural | `app/patterns/email_adapter.py` |
| Observer | Behavioral | `app/patterns/observer.py` |
| Strategy | Behavioral | `app/patterns/strategies.py` |

## Run locally
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py                    # open http://127.0.0.1:5000
```
Default admin (created on first start): `admin@campus.edu` / `admin123`.
Override with the environment variables `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `SECRET_KEY`.
The database file is created at `instance/cems.sqlite`.

## Run the tests
```bash
pytest tests/unit tests/integration --cov=app --cov-report=term-missing   # unit (mocks) + integration (real SQLite)
pytest tests/e2e -v                                                       # Selenium (needs Google Chrome)
```
Selenium tests skip automatically if Chrome or Selenium is missing.

## Continuous integration
`.github/workflows/ci.yml` (GitHub Actions) runs all tests on every push and pull request.

## Extending
- New notification channel (e.g. SMS): add a `NotificationChannel` + `NotificationCreator`, append the creator in `container.py`.
- New registration rule: add a `RegistrationStrategy` class and one entry in `_STRATEGIES`.
- New reaction to events (e.g. analytics): write an observer and `subject.attach(...)` it.

## Known limitations (future work)
No CSRF tokens, no password reset, email is simulated (no real SMTP), SQLite only.
