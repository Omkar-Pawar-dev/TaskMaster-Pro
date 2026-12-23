<div align="center">

# TaskMaster Pro

**A role-aware task management workspace built with Flask**

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.1-000000?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-D71F00?logo=sqlalchemy&logoColor=white)](https://www.sqlalchemy.org/)
[![Bootstrap](https://img.shields.io/badge/Bootstrap-5-7952B3?logo=bootstrap&logoColor=white)](https://getbootstrap.com/)

[Features](#features) • [Quick Start](#quick-start) • [Roles](#role-access) • [Configuration](#configuration) • [Deployment](#deployment)

</div>

---

## Overview

TaskMaster Pro is a lightweight, shared task board with authentication and role-based permissions. It supports read-only guest access, standard users, managers, and superadmins in a single Flask application.

Tasks are created in a shared dashboard, ordered newest first, and automatically removed once they are more than 48 hours old.

## Features

- **Shared dashboard** - Create and review tasks in one place
- **Four access levels** - Guest, Standard User, Manager, and Superadmin
- **Account administration** - Create users, reset passwords, and remove accounts
- **Role enforcement** - Route protection and account-management safeguards
- **Automatic cleanup** - Delete tasks older than two days
- **Flexible database** - SQLite for local use and PostgreSQL for deployment
- **Secure passwords** - Hashing through Werkzeug

## Tech Stack

| Area | Technology |
| --- | --- |
| Backend | Python, Flask |
| Database | SQLAlchemy, SQLite, PostgreSQL |
| Frontend | Jinja2, Bootstrap 5, Bootstrap Icons |
| Authentication | Flask sessions, Werkzeug password hashing |
| Production | Gunicorn |

## Role Access

| Role | Level | Capabilities |
| --- | :---: | --- |
| Guest | `0` | View the shared dashboard in read-only mode |
| Standard User | `1` | View and create tasks; change the account password |
| Manager | `2` | Standard access plus edit/delete tasks and create Level 1 users |
| Superadmin | `3` | Full access, including user creation and password resets |

Managers cannot delete users at or above their role level.

## Quick Start

### Prerequisites

- Python 3.10 or newer
- `pip`

### Installation

```bash
# Clone the repository
git clone https://github.com/Omkar-Pawar-dev/TaskMaster-Pro.git
cd TaskMaster-Pro

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# Start the application
python run.py
```

On Windows, activate the environment with:

```powershell
.venv\Scripts\activate
```

Open <http://localhost:5000> in your browser.

## Configuration

Create a `.env` file in the project root to customize the application:

```dotenv
SECRET_KEY=replace-with-a-long-random-value
DATABASE_URL=sqlite:///../todo.db
SUPERADMIN_USER=admin
SUPERADMIN_PASS=change-this-password
```

| Variable | Required | Description |
| --- | :---: | --- |
| `DATABASE_URL` | No | SQLAlchemy database URL. Defaults to SQLite when omitted. |
| `SECRET_KEY` | Recommended | Signs Flask sessions. The local default is `dev-key`. |
| `SUPERADMIN_USER` | No | Username for the initial superadmin account. |
| `SUPERADMIN_PASS` | With username | Password for the initial superadmin account. |

Database tables are created automatically at startup. PostgreSQL URLs beginning with `postgres://` are normalized to `postgresql://`.

The superadmin is seeded only when both `SUPERADMIN_USER` and `SUPERADMIN_PASS` are set and no matching user already exists.

## Running with Gunicorn

```bash
gunicorn run:app
```

## Deployment

For a platform such as Render:

1. Set the web process to `gunicorn run:app`.
2. Set `DATABASE_URL` to a PostgreSQL connection URL.
3. Set `SECRET_KEY` to a strong, random value.
4. Configure `SUPERADMIN_USER` and `SUPERADMIN_PASS`.
5. Deploy and use HTTPS with a persistent database.

> [!IMPORTANT]
> Never use the default secret key or seed credentials in a public deployment. Rotate the initial superadmin password after setup.

## Project Structure

```text
TaskMaster-Pro/
├── app/
│   ├── routes/
│   │   ├── auth.py       # Login and password management
│   │   ├── tasks.py      # Dashboard and task operations
│   │   └── admin.py      # User administration
│   ├── templates/
│   │   ├── index.html    # Shared task dashboard
│   │   └── login.html    # Role and credential selection
│   ├── __init__.py       # Application factory
│   ├── decorators.py     # Role-level route protection
│   └── models.py         # User and Todo models
├── requirements.txt
├── run.py
├── seed.py
└── README.md
```

## Security Notes

- Keep `SECRET_KEY` outside source control.
- Passwords are stored as Werkzeug hashes, not plaintext.
- Create production accounts through secure environment configuration or the application.
- Use HTTPS and rotate privileged credentials regularly.

## Contributing

Contributions are welcome.

1. Fork the repository.
2. Create a focused feature branch.
3. Commit your changes with a clear description.
4. Open a pull request.
