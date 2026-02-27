# TaskMaster Pro 🚀

TaskMaster Pro is a robust, multi-level Task Management system built with **Flask** and **PostgreSQL**. It features a modular architecture using Blueprints and a secure, role-based access control (RBAC) system.



## 🌟 Key Features

* **Role-Based Access Control (RBAC):** Four distinct tiers of access (Guest, User, Manager, Admin).
* **Automated Maintenance:** Integrated logic that automatically prunes tasks older than 48 hours.
* **Modular Architecture:** Refactored into specialized Blueprints (`auth`, `tasks`, `admin`) for scalability.
* **Modern UI:** A clean, tabbed interface with a right-aligned off-canvas sidebar for seamless navigation.
* **Auto-Seeding:** Automatic creation of a Superadmin account on deployment via environment variables.

---

## 🔑 Access Levels & Permissions

| Level | Role | Permissions |
| :--- | :--- | :--- |
| **0** | **Guest** | View-only access. No database footprint. |
| **1** | **User** | Can view and add tasks. Can change own password. |
| **2** | **Manager** | All Level 1 + can edit/delete tasks and create Level 1 users. |
| **3** | **Admin** | Full system control. Can delete users and update any user's password. |

---

## 🛠️ Project Structure

The project follows the **Application Factory** pattern to ensure clean imports and testing:



```text
/
├── app/
│   ├── routes/
│   │   ├── auth.py      # Login, Logout, and Password changes
│   │   ├── tasks.py     # Dashboard & Task CRUD (includes auto-expiry)
│   │   └── admin.py     # User Management & Admin password overrides
│   ├── decorators.py    # Security wrappers (@requires_level)
│   ├── models.py        # Database schemas (User, Todo)
│   └── __init__.py      # App initialization & Blueprint registration
├── templates/           # Jinja2 HTML templates
├── seed.py              # Logic to create initial Superadmin
└── run.py               # Entry point for the application