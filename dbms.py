from flask import Flask, request, redirect, url_for, session, render_template_string, flash
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "secret_key_change_this_in_production"
DB_PATH = "rbac_system.db"

# ==========================================
# 1. HTML TEMPLATES (Embedded for Single File)
# ==========================================

BASE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>RBAC System</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body class="bg-light">
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark mb-4">
        <div class="container">
            <a class="navbar-brand" href="{{ url_for('index') }}">RBAC Manager</a>
            <div class="collapse navbar-collapse">
                <ul class="navbar-nav ms-auto">
                    {% if session.get('user_id') %}
                        <li class="nav-item"><a class="nav-link" href="{{ url_for('users') }}">Users</a></li>
                        <li class="nav-item"><a class="nav-link" href="{{ url_for('roles') }}">Roles</a></li>
                        <li class="nav-item"><a class="nav-link" href="{{ url_for('permissions') }}">Permissions</a></li>
                        <li class="nav-item"><span class="nav-link text-warning">Logged in as: {{ session.username }}</span></li>
                        <li class="nav-item"><a class="btn btn-outline-light btn-sm ms-2 mt-1" href="{{ url_for('logout') }}">Logout</a></li>
                    {% else %}
                        <li class="nav-item"><a class="nav-link" href="{{ url_for('login') }}">Login</a></li>
                    {% endif %}
                </ul>
            </div>
        </div>
    </nav>
    <div class="container">
        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ category }}">{{ message }}</div>
                {% endfor %}
            {% endif %}
        {% endwith %}
        {% block content %}{% endblock %}
    </div>
</body>
</html>
"""

LOGIN_HTML = BASE_HTML.replace("{% block content %}{% endblock %}", """
<div class="row justify-content-center">
    <div class="col-md-4">
        <div class="card">
            <div class="card-header">Login</div>
            <div class="card-body">
                <form method="POST">
                    <div class="mb-3">
                        <label>Username</label>
                        <input type="text" name="username" class="form-control" required>
                    </div>
                    <div class="mb-3">
                        <label>Password</label>
                        <input type="password" name="password" class="form-control" required>
                    </div>
                    <button type="submit" class="btn btn-primary w-100">Login</button>
                </form>
                <div class="mt-2 text-muted small">Default: admin / admin</div>
            </div>
        </div>
    </div>
</div>
""")

INDEX_HTML = BASE_HTML.replace("{% block content %}{% endblock %}", """
<div class="jumbotron text-center">
    <h1 class="display-4">Welcome to Role Management</h1>
    <p class="lead">This is a demonstration of Role-Based Access Control (RBAC).</p>
    <hr class="my-4">
    {% if not session.get('user_id') %}
        <p>Please login to manage users, roles, and permissions.</p>
        <a class="btn btn-primary btn-lg" href="{{ url_for('login') }}" role="button">Login</a>
    {% else %}
        <p>Use the navigation bar to manage the system.</p>
        <div class="row mt-4">
            <div class="col-md-4">
                <div class="card text-white bg-secondary mb-3">
                    <div class="card-header">Manage Users</div>
                    <div class="card-body">
                        <p class="card-text">Create users and assign them roles.</p>
                        <a href="{{ url_for('users') }}" class="btn btn-light btn-sm">Go to Users</a>
                    </div>
                </div>
            </div>
            <div class="col-md-4">
                <div class="card text-white bg-secondary mb-3">
                    <div class="card-header">Manage Roles</div>
                    <div class="card-body">
                        <p class="card-text">Create roles and define what they represent.</p>
                        <a href="{{ url_for('roles') }}" class="btn btn-light btn-sm">Go to Roles</a>
                    </div>
                </div>
            </div>
            <div class="col-md-4">
                <div class="card text-white bg-secondary mb-3">
                    <div class="card-header">Manage Permissions</div>
                    <div class="card-body">
                        <p class="card-text">Define granular permissions for system actions.</p>
                        <a href="{{ url_for('permissions') }}" class="btn btn-light btn-sm">Go to Permissions</a>
                    </div>
                </div>
            </div>
        </div>
    {% endif %}
</div>
""")

USERS_HTML = BASE_HTML.replace("{% block content %}{% endblock %}", """
<h2>User Management</h2>
<div class="row">
    <div class="col-md-4">
        <div class="card p-3">
            <h5>Add New User</h5>
            <form method="POST">
                <div class="mb-2">
                    <input type="text" name="username" class="form-control" placeholder="Username" required>
                </div>
                <div class="mb-2">
                    <input type="password" name="password" class="form-control" placeholder="Password" required>
                </div>
                <div class="mb-2">
                    <select name="role_id" class="form-select">
                        {% for role in roles %}
                            <option value="{{ role.id }}">{{ role.role_name }}</option>
                        {% endfor %}
                    </select>
                </div>
                <button type="submit" class="btn btn-success w-100">Create User</button>
            </form>
        </div>
    </div>
    <div class="col-md-8">
        <table class="table table-striped">
            <thead><tr><th>ID</th><th>Username</th><th>Role</th></tr></thead>
            <tbody>
                {% for user in users %}
                <tr>
                    <td>{{ user.id }}</td>
                    <td>{{ user.username }}</td>
                    <td><span class="badge bg-info">{{ user.role_name }}</span></td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>
""")

ROLES_HTML = BASE_HTML.replace("{% block content %}{% endblock %}", """
<h2>Role Management</h2>
<div class="row">
    <div class="col-md-4">
        <div class="card p-3">
            <h5>Add New Role</h5>
            <form method="POST">
                <div class="mb-2">
                    <input type="text" name="role_name" class="form-control" placeholder="Role Name" required>
                </div>
                <button type="submit" class="btn btn-success w-100">Create Role</button>
            </form>
        </div>
    </div>
    <div class="col-md-8">
        <table class="table table-striped">
            <thead><tr><th>ID</th><th>Role Name</th><th>Actions</th></tr></thead>
            <tbody>
                {% for role in roles %}
                <tr>
                    <td>{{ role.id }}</td>
                    <td>{{ role.role_name }}</td>
                    <td>
                        <a href="{{ url_for('assign_permissions', role_id=role.id) }}" class="btn btn-sm btn-warning">Manage Permissions</a>
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>
""")

PERMISSIONS_HTML = BASE_HTML.replace("{% block content %}{% endblock %}", """
<h2>Permission Definitions</h2>
<div class="row">
    <div class="col-md-4">
        <div class="card p-3">
            <h5>Add Permission</h5>
            <form method="POST">
                <div class="mb-2">
                    <input type="text" name="perm_name" class="form-control" placeholder="Permission Name (e.g. edit_posts)" required>
                </div>
                <button type="submit" class="btn btn-success w-100">Add Permission</button>
            </form>
        </div>
    </div>
    <div class="col-md-8">
        <table class="table table-striped">
            <thead><tr><th>ID</th><th>Permission Name</th></tr></thead>
            <tbody>
                {% for perm in perms %}
                <tr><td>{{ perm.id }}</td><td>{{ perm.perm_name }}</td></tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>
""")

ASSIGN_HTML = BASE_HTML.replace("{% block content %}{% endblock %}", """
<h2>Assign Permissions to Role: <span class="text-primary">{{ role.role_name }}</span></h2>
<form method="POST">
    <div class="card p-4">
        <div class="row">
            {% for perm in perms %}
            <div class="col-md-4">
                <div class="form-check">
                    <input class="form-check-input" type="checkbox" name="perms" value="{{ perm.id }}" id="perm_{{ perm.id }}"
                    {% if perm.id in assigned %}checked{% endif %}>
                    <label class="form-check-label" for="perm_{{ perm.id }}">
                        {{ perm.perm_name }}
                    </label>
                </div>
            </div>
            {% endfor %}
        </div>
        <div class="mt-4">
            <button type="submit" class="btn btn-primary">Save Changes</button>
            <a href="{{ url_for('roles') }}" class="btn btn-secondary">Cancel</a>
        </div>
    </div>
</form>
""")


# ==========================================
# 2. DATABASE LOGIC
# ==========================================

def init_db():
    if os.path.exists(DB_PATH):
        return

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Create Tables
    c.execute("CREATE TABLE IF NOT EXISTS roles(id INTEGER PRIMARY KEY AUTOINCREMENT, role_name TEXT UNIQUE)")
    c.execute(
        "CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password TEXT, role_id INTEGER, FOREIGN KEY(role_id) REFERENCES roles(id))")
    c.execute("CREATE TABLE IF NOT EXISTS permissions(id INTEGER PRIMARY KEY AUTOINCREMENT, perm_name TEXT UNIQUE)")
    c.execute(
        "CREATE TABLE IF NOT EXISTS role_permissions(role_id INTEGER, perm_id INTEGER, PRIMARY KEY(role_id, perm_id))")

    # Seed Data
    print("Seeding Database...")

    # 1. Create Admin Role
    c.execute("INSERT OR IGNORE INTO roles (id, role_name) VALUES (1, 'Admin')")

    # 2. Create Admin User (password: admin)
    hashed = generate_password_hash("admin")
    c.execute("INSERT OR IGNORE INTO users (id, username, password, role_id) VALUES (1, 'admin', ?, 1)", (hashed,))

    # 3. Create Default Permissions
    default_perms = ["manage_users", "manage_roles", "manage_permissions"]
    for p in default_perms:
        c.execute("INSERT OR IGNORE INTO permissions (perm_name) VALUES (?)", (p,))

    # 4. Assign all permissions to Admin Role (ID 1)
    c.execute("SELECT id FROM permissions")
    all_perm_ids = c.fetchall()
    for pid in all_perm_ids:
        c.execute("INSERT OR IGNORE INTO role_permissions (role_id, perm_id) VALUES (1, ?)", (pid[0],))

    conn.commit()
    conn.close()
    print("Database Initialized.")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ==========================================
# 3. DECORATORS
# ==========================================

def login_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return wrap


def permission_required(perm_name):
    def decorator(f):
        @wraps(f)
        def wrap(*args, **kwargs):
            role_id = session.get("role_id")
            if not role_id:
                return redirect(url_for("logout"))

            conn = get_db()
            cur = conn.cursor()
            # Check if the user's role has the specific permission ID associated with the permission Name
            cur.execute("""
                SELECT 1 FROM role_permissions rp
                JOIN permissions p ON rp.perm_id = p.id
                WHERE rp.role_id = ? AND p.perm_name = ?
            """, (role_id, perm_name))
            has_permission = cur.fetchone() is not None
            conn.close()

            if not has_permission:
                flash(f"Access Denied: Requires permission '{perm_name}'", "danger")
                return redirect(request.referrer or url_for("index"))
            return f(*args, **kwargs)

        return wrap

    return decorator


# ==========================================
# 4. ROUTES
# ==========================================

@app.route("/")
def index():
    return render_template_string(INDEX_HTML)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["role_id"] = user["role_id"]
            session["username"] = user["username"]
            flash("Logged in successfully.", "success")
            return redirect(url_for("index"))
        else:
            flash("Invalid credentials.", "danger")

    return render_template_string(LOGIN_HTML)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


@app.route("/users", methods=["GET", "POST"])
@login_required
@permission_required("manage_users")
def users():
    conn = get_db()
    if request.method == "POST":
        username = request.form["username"]
        password = generate_password_hash(request.form["password"])
        role_id = request.form["role_id"]
        try:
            conn.execute("INSERT INTO users (username, password, role_id) VALUES (?, ?, ?)",
                         (username, password, role_id))
            conn.commit()
            flash(f"User {username} created.", "success")
        except sqlite3.IntegrityError:
            flash("Username already exists.", "danger")

    users_list = conn.execute(
        "SELECT u.id, u.username, r.role_name FROM users u LEFT JOIN roles r ON u.role_id=r.id").fetchall()
    roles_list = conn.execute("SELECT * FROM roles").fetchall()
    conn.close()
    return render_template_string(USERS_HTML, users=users_list, roles=roles_list)


@app.route("/roles", methods=["GET", "POST"])
@login_required
@permission_required("manage_roles")
def roles():
    conn = get_db()
    if request.method == "POST":
        role_name = request.form["role_name"]
        try:
            conn.execute("INSERT INTO roles (role_name) VALUES (?)", (role_name,))
            conn.commit()
            flash(f"Role {role_name} created.", "success")
        except sqlite3.IntegrityError:
            flash("Role name already exists.", "danger")

    roles_list = conn.execute("SELECT * FROM roles").fetchall()
    conn.close()
    return render_template_string(ROLES_HTML, roles=roles_list)


@app.route("/roles/assign/<int:role_id>", methods=["GET", "POST"])
@login_required
@permission_required("manage_roles")
def assign_permissions(role_id):
    conn = get_db()

    if request.method == "POST":
        selected_perms = request.form.getlist("perms")  # Returns list of perm_ids

        # 1. Clear existing permissions for this role
        conn.execute("DELETE FROM role_permissions WHERE role_id=?", (role_id,))

        # 2. Insert new selection
        for pid in selected_perms:
            conn.execute("INSERT INTO role_permissions (role_id, perm_id) VALUES (?, ?)", (role_id, pid))
        conn.commit()
        flash("Permissions updated successfully.", "success")
        conn.close()
        return redirect(url_for('roles'))

    role = conn.execute("SELECT * FROM roles WHERE id=?", (role_id,)).fetchone()
    all_perms = conn.execute("SELECT * FROM permissions").fetchall()

    # Get IDs of permissions currently assigned to this role
    assigned_rows = conn.execute("SELECT perm_id FROM role_permissions WHERE role_id=?", (role_id,)).fetchall()
    assigned_ids = [row["perm_id"] for row in assigned_rows]

    conn.close()
    return render_template_string(ASSIGN_HTML, role=role, perms=all_perms, assigned=assigned_ids)


@app.route("/permissions", methods=["GET", "POST"])
@login_required
@permission_required("manage_permissions")
def permissions():
    conn = get_db()
    if request.method == "POST":
        perm_name = request.form["perm_name"]
        try:
            conn.execute("INSERT INTO permissions (perm_name) VALUES (?)", (perm_name,))
            conn.commit()
            flash(f"Permission {perm_name} created.", "success")
        except sqlite3.IntegrityError:
            flash("Permission already exists.", "danger")

    perms_list = conn.execute("SELECT * FROM permissions").fetchall()
    conn.close()
    return render_template_string(PERMISSIONS_HTML, perms=perms_list)


# ==========================================
# 5. MAIN ENTRY POINT
# ==========================================
if __name__ == "__main__":
    init_db()  # Run DB setup once on start
    print("Server running. Login with 'admin' / 'admin'")
    app.run(debug=True, port=5001)