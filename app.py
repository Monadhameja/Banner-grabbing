from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "secret_key"

DB_PATH = "users.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        role_id INTEGER
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS roles(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role_name TEXT UNIQUE
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS permissions(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        perm_name TEXT UNIQUE
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS role_permissions(
        role_id INTEGER,
        perm_id INTEGER,
        PRIMARY KEY(role_id, perm_id)
    )""")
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
            cur.execute("""SELECT 1 FROM role_permissions rp
                JOIN permissions p ON rp.perm_id=p.id
                WHERE rp.role_id=? AND p.perm_name=?""",(role_id,perm_name))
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
