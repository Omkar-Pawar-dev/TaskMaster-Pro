# TaskMaster Pro

TaskMaster Pro is a role-based task management web application built with Flask, SQLAlchemy, Jinja2, and Bootstrap. It provides a shared task dashboard, automatic two-day task cleanup, and separate access levels for guests, users, managers, and superadmins.

## Features

- User authentication with session-based role selection
- Guest, standard user, manager, and superadmin access levels
- Shared task dashboard with task creation
- Task editing and deletion for managers and above
- User creation and account management
- Password changes and superadmin password resets
- Automatic deletion of tasks older than 48 hours
- SQLite support for local development and PostgreSQL support for deployment
- Automatic database table creation and optional superadmin seeding

## Tech Stack

- Python and Flask
- Flask-SQLAlchemy
- SQLAlchemy
- Jinja2
- Werkzeug password hashing
- Bootstrap 5 and Bootstrap Icons
- SQLite locally
- PostgreSQL in production
- Gunicorn for production hosting

## Role Permissions

| Level | Role | Permissions |
| --- | --- | --- |
| 0 | Guest | Open the task dashboard in read-only mode |
| 1 | Standard User | View tasks and add new tasks; change their own password |
| 2 | Manager | Standard-user permissions plus edit/delete tasks and create standard users |
| 3 | Superadmin | Full access, including creating users and resetting any user's password |

Managers cannot remove users at the same or a higher role level.

## Project Structure

```text
TaskMaster-Pro/
├── app/
│   ├── routes/
│   │   ├── auth.py       # Login, logout, and password changes
│   │   ├── tasks.py      # Dashboard and task operations
│   │   └── admin.py      # User creation and account administration
│   ├── templates/
│   │   ├── index.html    # Main task dashboard
│   │   └── login.html    # Role and credential selection
│   ├── __init__.py       # Application factory and database setup
│   ├── decorators.py     # Role-level route protection
│   └── models.py         # User and Todo models
├── requirements.txt      # Python dependencies
├── run.py                # Application entry point
├── seed.py               # Superadmin seeding logic
└── Readme.md
```

## Local Setup

### 1. Clone the repository

```bash
git clone <repository-url>
cd TaskMaster-Pro
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
```

On Windows, activate it with:

```powershell
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root if you want to customize the local configuration:

```dotenv
SECRET_KEY=replace-with-a-long-random-value
SUPERADMIN_USER=admin
SUPERADMIN_PASS=change-this-password
```

`SECRET_KEY`, `SUPERADMIN_USER`, and `SUPERADMIN_PASS` are optional for a basic local run, but they are recommended:

- `DATABASE_URL` selects the database. When omitted, TaskMaster Pro uses a local SQLite database.
- `SECRET_KEY` signs session data. It defaults to `dev-key` when omitted.
- `SUPERADMIN_USER` and `SUPERADMIN_PASS` create the initial level-3 account when the application starts.

### 5. Start the application

```bash
python run.py
```

Open `http://localhost:5000` in a browser.

For a production-style local run:

```bash
gunicorn run:app
```

## Database Behavior

The application creates database tables automatically when the application factory starts. If `DATABASE_URL` is not set, SQLAlchemy uses the local SQLite database `todo.db`.

PostgreSQL URLs beginning with `postgres://` are automatically normalized to `postgresql://` for SQLAlchemy compatibility.

The superadmin account is seeded only when `SUPERADMIN_USER` is configured and no user with that username already exists. `SUPERADMIN_PASS` must also be set for seeding to succeed.

## Deployment

When deploying to a platform such as Render:

1. Use `gunicorn run:app` as the web process command.
2. Set `DATABASE_URL` to the PostgreSQL connection URL.
3. Set `SECRET_KEY` to a strong random value.
4. Set `SUPERADMIN_USER` and `SUPERADMIN_PASS` to the initial administrator credentials.
5. Redeploy after changing environment variables.

Use HTTPS and a persistent database in production. Also rotate the superadmin password after the first deployment.

## Task Lifecycle

- Tasks are visible to every authenticated role and to guests.
- Tasks are created by level-1 or higher users.
- Tasks are ordered by newest creation time first.
- Tasks older than two days are deleted automatically when the dashboard is opened.

## Development Notes

- Keep `SECRET_KEY` out of source control.
- Do not use the default secret key in production.
- Create account credentials through the application or the environment-based superadmin seed rather than storing plaintext passwords in code.
- Passwords are stored as Werkzeug password hashes.
