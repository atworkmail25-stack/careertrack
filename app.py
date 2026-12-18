import os
import sqlite3
from functools import wraps
from pathlib import Path
from datetime import date

from flask import Flask, render_template, request, redirect, url_for, session, flash, g
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "careertrack.db"

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-this-secret")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("COOKIE_SECURE", "0") == "1"
CSRFProtect(app)

STATUSES = ["Applied", "Assessment", "Interview", "Offer", "Rejected"]

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    with sqlite3.connect(DATABASE) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            location TEXT DEFAULT '',
            job_type TEXT DEFAULT 'Full-time',
            status TEXT NOT NULL DEFAULT 'Applied',
            applied_on TEXT NOT NULL,
            job_url TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_apps_user_date
        ON applications(user_id, applied_on DESC);
        """)

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "info")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped

@app.route("/")
def home():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or len(name) > 80:
            flash("Enter a name (up to 80 characters).", "error")
        elif "@" not in email or len(email) > 150:
            flash("Enter a valid email address.", "error")
        elif len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
        else:
            try:
                db = get_db()
                cur = db.execute(
                    "INSERT INTO users(name, email, password_hash) VALUES (?, ?, ?)",
                    (name, email, generate_password_hash(password))
                )
                db.commit()
                session.clear()
                session["user_id"] = cur.lastrowid
                session["user_name"] = name
                flash("Your account is ready. Welcome to CareerTrack!", "success")
                return redirect(url_for("dashboard"))
            except sqlite3.IntegrityError:
                flash("An account with that email already exists.", "error")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT id, name, password_hash FROM users WHERE email = ?", (email,)
        ).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("dashboard"))
        flash("Email or password was incorrect.", "error")
    return render_template("login.html")

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    user_id = session["user_id"]
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    if status not in STATUSES:
        status = ""
    sql = "SELECT * FROM applications WHERE user_id = ?"
    params = [user_id]
    if q:
        sql += " AND (company LIKE ? OR role LIKE ? OR location LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like, like])
    if status:
        sql += " AND status = ?"
        params.append(status)
    sql += " ORDER BY applied_on DESC, id DESC"
    applications = db.execute(sql, params).fetchall()

    totals = db.execute("""
        SELECT COUNT(*) AS total,
        SUM(CASE WHEN status='Interview' THEN 1 ELSE 0 END) AS interviews,
        SUM(CASE WHEN status='Offer' THEN 1 ELSE 0 END) AS offers,
        SUM(CASE WHEN status='Rejected' THEN 1 ELSE 0 END) AS rejected
        FROM applications WHERE user_id=?
    """, (user_id,)).fetchone()

    status_rows = db.execute("""
        SELECT status, COUNT(*) AS count FROM applications
        WHERE user_id=? GROUP BY status
    """, (user_id,)).fetchall()
    chart_labels = [row["status"] for row in status_rows]
    chart_values = [row["count"] for row in status_rows]

    return render_template(
        "dashboard.html", applications=applications, totals=totals,
        statuses=STATUSES, selected_status=status, q=q,
        chart_labels=chart_labels, chart_values=chart_values
    )

@app.route("/applications/add", methods=["GET", "POST"])
@login_required
def add_application():
    if request.method == "POST":
        company = request.form.get("company", "").strip()
        role = request.form.get("role", "").strip()
        applied_on = request.form.get("applied_on", "").strip()
        status = request.form.get("status", "Applied")
        job_type = request.form.get("job_type", "Full-time")
        location = request.form.get("location", "").strip()
        job_url = request.form.get("job_url", "").strip()
        notes = request.form.get("notes", "").strip()

        if not company or not role or not applied_on:
            flash("Company, role and application date are required.", "error")
        elif status not in STATUSES:
            flash("Choose a valid application status.", "error")
        elif job_type not in ["Full-time", "Internship", "Part-time", "Contract"]:
            flash("Choose a valid job type.", "error")
        else:
            try:
                date.fromisoformat(applied_on)
                if job_url and not job_url.startswith(("http://", "https://")):
                    raise ValueError
                get_db().execute("""
                    INSERT INTO applications
                    (user_id, company, role, location, job_type, status, applied_on, job_url, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (session["user_id"], company, role, location, job_type,
                      status, applied_on, job_url, notes))
                get_db().commit()
                flash("Application saved.", "success")
                return redirect(url_for("dashboard"))
            except ValueError:
                flash("Enter a valid date and a URL beginning with http:// or https://.", "error")
    return render_template("application_form.html", item=None, statuses=STATUSES, today=date.today().isoformat())

@app.route("/applications/<int:app_id>/edit", methods=["GET", "POST"])
@login_required
def edit_application(app_id):
    db = get_db()
    item = db.execute(
        "SELECT * FROM applications WHERE id=? AND user_id=?",
        (app_id, session["user_id"])
    ).fetchone()
    if item is None:
        flash("Application not found.", "error")
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        company = request.form.get("company", "").strip()
        role = request.form.get("role", "").strip()
        applied_on = request.form.get("applied_on", "").strip()
        status = request.form.get("status", "Applied")
        job_type = request.form.get("job_type", "Full-time")
        location = request.form.get("location", "").strip()
        job_url = request.form.get("job_url", "").strip()
        notes = request.form.get("notes", "").strip()
        try:
            date.fromisoformat(applied_on)
            valid = bool(company and role and status in STATUSES and
                         job_type in ["Full-time", "Internship", "Part-time", "Contract"] and
                         (not job_url or job_url.startswith(("http://", "https://"))))
        except ValueError:
            valid = False
        if not valid:
            flash("Check the required fields, date, job type, status and URL.", "error")
        else:
            db.execute("""
                UPDATE applications SET company=?, role=?, location=?, job_type=?,
                status=?, applied_on=?, job_url=?, notes=?
                WHERE id=? AND user_id=?
            """, (company, role, location, job_type, status, applied_on, job_url,
                  notes, app_id, session["user_id"]))
            db.commit()
            flash("Application updated.", "success")
            return redirect(url_for("dashboard"))
    return render_template("application_form.html", item=item, statuses=STATUSES, today=date.today().isoformat())

@app.route("/applications/<int:app_id>/delete", methods=["POST"])
@login_required
def delete_application(app_id):
    db = get_db()
    db.execute("DELETE FROM applications WHERE id=? AND user_id=?",
               (app_id, session["user_id"]))
    db.commit()
    flash("Application deleted.", "success")
    return redirect(url_for("dashboard"))

@app.context_processor
def inject_globals():
    return {"current_year": date.today().year}

if __name__ == "__main__":
    init_db()
    app.run(debug=os.environ.get("FLASK_DEBUG", "0") == "1")
