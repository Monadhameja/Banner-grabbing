import os

# Project files and their content
files = {
    "app.py": """from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3

app = Flask(__name__)
app.secret_key = "secret_key"

DB_PATH = "users.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(\"\"\"CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        role_id INTEGER
    )\"\"\")
    c.execute(\"\"\"CREATE TABLE IF NOT EXISTS roles(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role_name TEXT UNIQUE
    )\"\"\")
    c.execute(\"\"\"CREATE TABLE IF NOT EXISTS permissions(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        perm_name TEXT UNIQUE
    )\"\"\")
    c.execute(\"\"\"CREATE TABLE IF NOT EXISTS role_permissions(
        role_id INTEGER,
        perm_id INTEGER,
        PRIMARY KEY(role_id, perm_id)
    )\"\"\")
    # default admin role and user
    c.execute("INSERT OR IGNORE INTO roles (id, role_name) VALUES (1, 'Admin')")
    hashed = generate_password_hash("admin")
    c.execute("INSERT OR IGNORE INTO users (id, username, password, role_id) VALUES (1,'admin',?,1)", (hashed,))
    # default permissions
    perms = ["manage_users","manage_roles","manage_permissions"]
    for p in perms:
        c.execute("INSERT OR IGNORE INTO permissions (perm_name) VALUES (?)",(p,))
    # assign all permissions to Admin
    c.execute("SELECT id FROM roles WHERE role_name='Admin'")
    role_id = c.fetchone()[0]
    c.execute("SELECT id FROM permissions")
    perm_ids = c.fetchall()
    for pid in perm_ids:
        c.execute("INSERT OR IGNORE INTO role_permissions (role_id, perm_id) VALUES (?,?)",(role_id,pid[0]))
    conn.commit()
    conn.close()

if not os.path.exists(DB_PATH):
    init_db()

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

from functools import wraps

def login_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrap

def permission_required(perm_name):
    def decorator(f):
        @wraps(f)
        def wrap(*args, **kwargs):
            role_id = session.get("role_id")
            conn = get_db()
            cur = conn.cursor()
            cur.execute(\"\"\"SELECT 1 FROM role_permissions rp
                JOIN permissions p ON rp.perm_id=p.id
                WHERE rp.role_id=? AND p.perm_name=?\"\"",(role_id,perm_name))
            ok = cur.fetchone() is not None
            conn.close()
            if not ok:
                return "403 Forbidden"
            return f(*args, **kwargs)
        return wrap
    return decorator

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        username=request.form["username"]
        password=request.form["password"]
        conn=get_db()
        user=conn.execute("SELECT * FROM users WHERE username=?",(username,)).fetchone()
        conn.close()
        if user and check_password_hash(user["password"],password):
            session["user_id"]=user["id"]
            session["role_id"]=user["role_id"]
            session["username"]=username
            return redirect(url_for("index"))
        else:
            return "Invalid credentials"
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/users", methods=["GET","POST"])
@login_required
@permission_required("manage_users")
def users():
    conn=get_db()
    if request.method=="POST":
        username=request.form["username"]
        password=generate_password_hash(request.form["password"])
        role_id=request.form["role_id"]
        conn.execute("INSERT INTO users (username,password,role_id) VALUES (?,?,?)",(username,password,role_id))
        conn.commit()
    users=conn.execute("SELECT u.id,u.username,r.role_name FROM users u LEFT JOIN roles r ON u.role_id=r.id").fetchall()
    roles=conn.execute("SELECT * FROM roles").fetchall()
    conn.close()
    return render_template("users.html",users=users,roles=roles)

@app.route("/roles", methods=["GET","POST"])
@login_required
@permission_required("manage_roles")
def roles():
    conn=get_db()
    if request.method=="POST":
        role_name=request.form["role_name"]
        conn.execute("INSERT INTO roles (role_name) VALUES (?)",(role_name,))
        conn.commit()
    roles=conn.execute("SELECT * FROM roles").fetchall()
    conn.close()
    return render_template("roles.html",roles=roles)

@app.route("/roles/assign/<int:role_id>", methods=["GET","POST"])
@login_required
@permission_required("manage_roles")
def assign_permissions(role_id):
    conn=get_db()
    if request.method=="POST":
        selected=request.form.getlist("perms")
        conn.execute("DELETE FROM role_permissions WHERE role_id=?",(role_id,))
        for pid in selected:
            conn.execute("INSERT INTO role_permissions (role_id,perm_id) VALUES (?,?)",(role_id,pid))
        conn.commit()
    role=conn.execute("SELECT * FROM roles WHERE id=?",(role_id,)).fetchone()
    perms=conn.execute("SELECT * FROM permissions").fetchall()
    assigned=conn.execute("SELECT perm_id FROM role_permissions WHERE role_id=?",(role_id,)).fetchall()
    assigned_ids=[a["perm_id"] for a in assigned]
    conn.close()
    return render_template("assign_permissions.html",role=role,perms=perms,assigned=assigned_ids)

@app.route("/permissions", methods=["GET","POST"])
@login_required
@permission_required("manage_permissions")
def permissions():
    conn=get_db()
    if request.method=="POST":
        perm_name=request.form["perm_name"]
        conn.execute("INSERT INTO permissions (perm_name) VALUES (?)",(perm_name,))
        conn.commit()
    perms=conn.execute("SELECT * FROM permissions").fetchall()
    conn.close()
    return render_template("permissions.html",perms=perms)

if __name__=="__main__":
    app.run(debug=True)
""",
    "templates/base.html": """<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>User Role Permission</title>
<link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
</head>
<body>
<nav>
  <a href="{{ url_for('index') }}">Home</a>
  {% if session.username %}
    | Logged in as <b>{{ session.username }}</b>
    | <a href="{{ url_for('users') }}">Users</a>
    | <a href="{{ url_for('roles') }}">Roles</a>
    | <a href="{{ url_for('permissions') }}">Permissions</a>
    | <a href="{{ url_for('logout') }}">Logout</a>
  {% else %}
    | <a href="{{ url_for('login') }}">Login</a>
  {% endif %}
</nav>
<hr>
{% block content %}{% endblock %}
</body>
</html>""",
    "templates/index.html": """{% extends 'base.html' %}{% block content %}
<h1>Welcome to User Role & Permission System</h1>
<p>Default admin: <b>admin/admin</b></p>
{% endblock %}""",
    "templates/login.html": """{% extends 'base.html' %}{% block content %}
<h2>Login</h2>
<form method="post">
Username: <input name="username" required><br>
Password: <input type="password" name="password" required><br>
<button type="submit">Login</button>
</form>
{% endblock %}""",
    "templates/users.html": """{% extends 'base.html' %}{% block content %}
<h2>Users</h2>
<form method="post">
Username: <input name="username" required>
Password: <input name="password" required>
Role: <select name="role_id">
{% for r in roles %}
<option value="{{ r.id }}">{{ r.role_name }}</option>
{% endfor %}
</select>
<button type="submit">Add User</button>
</form>
<h3>Existing Users</h3>
<ul>
{% for u in users %}
<li>{{ u.username }} ({{ u.role_name }})</li>
{% endfor %}
</ul>
{% endblock %}""",
    "templates/roles.html": """{% extends 'base.html' %}{% block content %}
<h2>Roles</h2>
<form method="post">
Role: <input name="role_name" required>
<button type="submit">Add Role</button>
</form>
<h3>Existing Roles</h3>
<ul>
{% for r in roles %}
<li>{{ r.role_name }} - <a href="{{ url_for('assign_permissions',role_id=r.id) }}">Assign Permissions</a></li>
{% endfor %}
</ul>
{% endblock %}""",
    "templates/assign_permissions.html": """{% extends 'base.html' %}{% block content %}
<h2>Assign Permissions to {{ role.role_name }}</h2>
<form method="post">
{% for p in perms %}
<input type="checkbox" name="perms" value="{{ p.id }}" {% if p.id in assigned %}checked{% endif %}> {{ p.perm_name }}<br>
{% endfor %}
<button type="submit">Save</button>
</form>
{% endblock %}""",
    "templates/permissions.html": """{% extends 'base.html' %}{% block content %}
<h2>Permissions</h2>
<form method="post">
<input name="perm_name" required>
<button type="submit">Add Permission</button>
</form>
<h3>Existing Permissions</h3>
<ul>
{% for p in perms %}
<li>{{ p.perm_name }}</li>
{% endfor %}
</ul>
{% endblock %}""",
    "static/style.css": """body { font-family: Arial; margin: 20px; }
nav a { margin: 0 10px; }"""
}

# Create folders
os.makedirs("app/templates", exist_ok=True)
os.makedirs("static", exist_ok=True)

# Create files
for path, content in files.items():
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

print("Project files created! Now run 'app.py' in PyCharm.")
