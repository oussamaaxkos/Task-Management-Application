# TaskFlow

A task management web app built with Django and deployed on AWS with Docker.

## Current architecture

![Current architecture of TaskFlow](backend/static/images/now.jpeg)

## Future architecture (planned, not built yet)

![Planned architecture of TaskFlow](backend/static/images/future.jpeg)

**Live demo:** https://taskoax.duckdns.org (available only while the server is running)

## Features

- Register, log in with email, and log out
- Require email verification to activate new accounts
- Reset passwords through email
- Create and delete tasks
- Update task status: Pending, In Progress, Completed
- Share tasks with other users
- Receive real-time in-app notifications when a shared task status changes, with unread notifications saved for later
- Email collaborators when a shared task status changes

## Technologies

| Area | Tools |
|---|---|
| Backend | Python 3.12, Django 5.2 |
| Frontend | HTML, CSS |
| Database | PostgreSQL 17 |
| Servers | Nginx, Gunicorn, Daphne, Django Channels |
| Realtime messaging | Redis |
| Containers | Docker, Docker Compose |
| Cloud | AWS EC2 (Ubuntu), Elastic IP |
| HTTPS | Let's Encrypt (Certbot), DuckDNS |
| CI/CD | GitHub Actions |

## Run locally

You need Git and Docker Desktop.

1. Clone the repository and open its folder.
2. Copy the example settings file (`cp .env.example .env`).
3. Fill in `.env`:

```
POSTGRES_DB=taskflow
POSTGRES_USER=taskflow
POSTGRES_PASSWORD=choose-a-password
DJANGO_SECRET_KEY=choose-a-long-random-text
DEBUG=False
ALLOWED_HOSTS=localhost,127.0.0.1
SMTP_EMAIL=your-gmail-address@gmail.com
SMTP_SECRET_KEY=your-16-character-google-app-password
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USE_TLS=True
```

4. Start the app:

```
docker compose up --build
```

5. Open http://localhost

New accounts stay inactive until the user follows the verification link sent by email. Configure `SMTP_EMAIL` and `SMTP_SECRET_KEY` with the Gmail account and its app password. Keep `.env` private and never commit the app password.

## Deployment

The app runs on one EC2 instance. On the server, `.env` also contains:

```
HTTPS=True
COMPOSE_FILE=docker-compose.yml:docker-compose.prod.yml
```

The production files expect a Let's Encrypt certificate for the domain in `nginx/nginx.prod.conf`.

## CI/CD

1. A push to `main` starts the tests in GitHub Actions.
2. If they pass, the `production` branch is updated.
3. The server checks that branch every 5 minutes and rebuilds the containers when it changes.

## Backups

A nightly job on the server saves a compressed PostgreSQL dump and removes old ones. The dumps are stored on the server's disk, so copy them elsewhere regularly.

## Next steps

- More automated tests
- Monitoring with CloudWatch
- File attachments with Amazon S3
- Managed database with Amazon RDS