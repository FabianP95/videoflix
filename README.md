# Videoflix Backend

Backend for **Videoflix**, a Netflix-like video streaming platform. Built with
Django REST Framework, PostgreSQL, Redis (caching + job queue), django-rq and
ffmpeg (HLS encoding). The frontend is a separate project and talks to this API.

## Features

- **Registration with email confirmation** – new users are inactive until they
  click the activation link sent by email.
- **JWT authentication via httpOnly cookies** – access and refresh token are
  stored in cookies (`access_token`, `refresh_token`), never in the response body.
- **Token refresh and logout** – the refresh token is blacklisted on logout.
- **Password reset by email** – the responses never reveal whether an email is
  registered.
- **Video upload via Django admin** – after upload, background jobs
  - convert the video with ffmpeg into HLS streams in **480p, 720p and 1080p**
  - create a thumbnail (frame at second 3) if none was uploaded
- **HLS streaming** – playlist (`index.m3u8`) and segments (`.ts`) are served
  per resolution.
- **Caching** – the video list is cached in Redis for 15 minutes and is cleared
  automatically when a video is created, updated or deleted.
- **Automatic cleanup** – deleting a video removes its original file, thumbnail
  and all HLS files.

## Tech Stack

| Area            | Technology                                   |
| --------------- | -------------------------------------------- |
| Framework       | Django 6, Django REST Framework              |
| Auth            | djangorestframework-simplejwt (cookie based) |
| Database        | PostgreSQL                                   |
| Cache / Queue   | Redis, django-redis, django-rq               |
| Video encoding  | ffmpeg                                       |
| Server          | gunicorn, whitenoise (static files)          |
| Infrastructure  | Docker, Docker Compose                       |
| Lint / CI       | ruff, GitHub Actions                         |

## Project Structure

```
videoflix/
├── core/               # Django project (settings, urls, wsgi/asgi)
├── user_auth_app/      # Custom user, registration, login, activation, password reset
│   ├── api/            # Serializers, views, urls, cookie JWT authentication
│   ├── templates/      # HTML email templates
│   ├── signals.py      # Enqueues activation / reset emails
│   └── tasks.py        # Email sending jobs (RQ worker)
├── video_app/          # Video model, HLS streaming, thumbnails
│   ├── api/            # Serializers, views, urls
│   ├── signals.py      # Enqueues conversion / thumbnail jobs, cache + file cleanup
│   ├── tasks.py        # ffmpeg jobs (RQ worker)
│   └── utils.py        # Qualities, cache helpers
├── backend.Dockerfile
├── backend.entrypoint.sh
├── docker-compose.yml
└── .env.template
```

## Getting Started (Docker)

### Requirements

- [Docker](https://www.docker.com/) and Docker Compose
- An SMTP account for sending emails

### 1. Clone the repository

```bash
git clone <repository-url>
cd videoflix
```

### 2. Create the `.env` file

```bash
cp .env.template .env
```

Fill in the values (see [Environment Variables](#environment-variables)).

### 3. Start the containers

```bash
docker compose up --build
```

On startup the entrypoint script

1. waits for PostgreSQL,
2. runs `collectstatic`, `makemigrations` and `migrate`,
3. creates a superuser from the `DJANGO_SUPERUSER_*` variables,
4. starts an RQ worker (`rqworker default`),
5. starts gunicorn on port **8000**.

The API is now available at `http://localhost:8000/api/`.

### 4. Start the frontend

The frontend is static HTML/JS and must be served with the `frontend/` folder as
the **web root** (all paths like `/shared/js/...` and `/assets/...` are absolute).
Using the VS Code extension **Live Server**:

1. Open the `frontend/` folder as its own VS Code window.
   The frontend ships with `frontend/.vscode/settings.json`, which pins
   Live Server to port **5502**.
2. Start Live Server and open `http://127.0.0.1:5502/index.html` in the browser.

Use exactly this origin (`127.0.0.1`, port `5502`): it is allowed by
`CORS_ALLOWED_ORIGINS` in `core/settings.py`, and the activation / password
reset links in the emails point to `FRONTEND_URL`.

Matching `.env` value:

```env
FRONTEND_URL=http://127.0.0.1:5502
```

No trailing slash and no `/frontend` suffix – the backend appends paths like
`/pages/auth/activate.html?...` to this value. After changing `.env`, recreate
the containers so the new value is loaded:

```bash
docker compose up -d --force-recreate
```

### 5. Upload videos

Log in to the Django admin at `http://localhost:8000/admin/` with the superuser
and create a video. Conversion and thumbnail jobs can be monitored at
`http://localhost:8000/django-rq/`.

## Environment Variables

| Variable                                   | Description                                           |
| ------------------------------------------ | ----------------------------------------------------- |
| `DJANGO_SECRET_KEY`                        | Django secret key                                     |
| `DJANGO_DEBUG`                             | `True` / `False` (defaults to `False`)                |
| `ALLOWED_HOSTS`                            | Comma separated list of hosts                         |
| `CSRF_TRUSTED_ORIGINS`                     | Comma separated list of trusted origins               |
| `FRONTEND_URL`                             | Base url of the frontend, used for links in emails, e.g. `http://127.0.0.1:5502` (no trailing slash, see [Start the frontend](#4-start-the-frontend)) |
| `DJANGO_SUPERUSER_USERNAME` / `_PASSWORD` / `_EMAIL` | Superuser created on startup                |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`        | PostgreSQL credentials                                |
| `DB_HOST`, `DB_PORT`                       | PostgreSQL host (`db` in Docker) and port             |
| `REDIS_LOCATION`                           | Redis url for the cache, e.g. `redis://redis:6379/1`  |
| `REDIS_HOST`, `REDIS_PORT`, `REDIS_DB`     | Redis connection for the RQ queue                     |
| `EMAIL_HOST`                               | SMTP server, e.g. `smtp.gmail.com` (required)         |
| `EMAIL_PORT`                               | SMTP port (defaults to `587`)                         |
| `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`   | SMTP credentials (required)                           |
| `EMAIL_USE_TLS`                            | Use STARTTLS, `True` / `False` (defaults to `True`)   |
| `EMAIL_USE_SSL`                            | Use SSL, `True` / `False` (defaults to `False`) – only one of TLS / SSL may be `True` |
| `DEFAULT_FROM_EMAIL`                       | Sender address of all emails                          |

### Email (SMTP)

Emails are sent via SMTP using Django's `MAILERS` setting (`core/settings.py`).
The app does not start if `EMAIL_HOST`, `EMAIL_HOST_USER` or
`EMAIL_HOST_PASSWORD` is missing.

Example configuration for **Gmail**:

```env
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_USE_SSL=False
EMAIL_HOST_USER=your.address@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=your.address@gmail.com
```

Gmail requires 2-step verification and an
[app password](https://support.google.com/accounts/answer/185833) – your
normal account password will not work. Alternatively use port `465` with
`EMAIL_USE_SSL=True` and `EMAIL_USE_TLS=False`.

To check the configuration, send a test email from the Django shell:

```bash
docker compose exec web python manage.py shell -c "from django.core.mail import send_mail; print(send_mail('Test', 'Hello from Videoflix', None, ['your.address@gmail.com']))"
```

`1` means the email was sent.

## API Endpoints

All endpoints are prefixed with `/api/`. Authentication is done with the
`access_token` cookie set by the login.

### Authentication

| Method | Endpoint                                   | Auth | Description                                       |
| ------ | ------------------------------------------ | ---- | ------------------------------------------------- |
| POST   | `register/`                                | –    | Register a user (`email`, `password`, `confirmed_password`) and send the activation email |
| GET    | `activate/<uidb64>/<token>/`               | –    | Activate the account                              |
| POST   | `login/`                                   | –    | Log in (`email`, `password`), sets the auth cookies |
| POST   | `logout/`                                  | ✔    | Blacklist the refresh token and delete the cookies |
| POST   | `token/refresh/`                           | –    | Create a new access token from the refresh cookie |
| POST   | `password_reset/`                          | –    | Send a password reset email (`email`)             |
| POST   | `password_confirm/<uidb64>/<token>/`       | –    | Set a new password (`new_password`, `confirm_password`) |

### Videos

| Method | Endpoint                                              | Auth | Description                          |
| ------ | ----------------------------------------------------- | ---- | ------------------------------------ |
| GET    | `video/`                                              | ✔    | List of all videos (cached 15 min)   |
| GET    | `video/<movie_id>/<resolution>/index.m3u8`            | ✔    | HLS playlist (`480p`, `720p`, `1080p`) |
| GET    | `video/<movie_id>/<resolution>/<segment>/`            | ✔    | Single HLS segment (`.ts`)           |

### Other

| Endpoint       | Description                          |
| -------------- | ------------------------------------ |
| `/admin/`      | Django admin (video upload)          |
| `/django-rq/`  | Dashboard of the RQ queues and jobs  |

## Tests

The tests use an in-memory cache and mock the RQ queue, so neither Redis nor
ffmpeg is needed.

```bash
docker compose exec web python manage.py test
```

## Linting

```bash
docker compose exec web ruff check .
```

## CI

GitHub Actions (`.github/workflows/ci.yml`) runs on every push and pull request
to `main`:

1. **Lint** – `ruff check`
2. **Tests** – `manage.py check` and `manage.py test` with PostgreSQL and Redis
   service containers
