"""
Meridian Expenses — staff expense portal.

*** INTENTIONALLY VULNERABLE. TEACHING ARTEFACT. ***
Issued for CCT MSc Cybersecurity, Secure Programming and Scripting, CA1.
Do not deploy. Do not expose beyond localhost. Contains no real data.

There are more than six distinct, independently exploitable defects in this
file and its siblings. They are not marked.
"""
import hashlib
import os

import sqlite3

from werkzeug.security import check_password_hash

from flask import (Flask, g, redirect, render_template, request, session,
                   send_file, url_for)

app = Flask(__name__)
app.secret_key = os.environ["MERIDIAN_SECRET_KEY"]       # fixed across every deployment
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "expenses.db")


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close(_exc):
    d = g.pop("db", None)
    if d is not None:
        d.close()




@app.route("/", methods=["GET"])
def index():
    if "uid" not in session:
        return redirect(url_for("login"))
    rows = db().execute(
        "SELECT * FROM claims WHERE user_id = ? ORDER BY id DESC",
        (session["uid"],),
    ).fetchall()
    return render_template("index.html", claims=rows, user=session.get("name"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        u = request.form.get("username", "")
        p = request.form.get("password", "")

        row = db().execute(
            "SELECT id, name, role, password FROM users "
            "WHERE username = ?",
            (u,)
        ).fetchone()

        if row and check_password_hash(row["password"], p):
            session.clear()
            session["uid"] = row["id"]
            session["name"] = row["name"]
            session["role"] = row["role"]
            return redirect(url_for("index"))

        error = "Invalid username or password."

    return render_template("login.html", error=error)
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/claim/<int:cid>")
def claim(cid):
    if "uid" not in session:
        return redirect(url_for("login"))

    row = db().execute(
        "SELECT * FROM claims WHERE id = ?", (cid,)
    ).fetchone()

    if row is None:
        return "Not found", 404

    if row["user_id"] != session["uid"]:
        return "Forbidden", 403

    return render_template("claim.html", c=row)


@app.route("/claim/new", methods=["POST"])
def new_claim():
    db().execute(
        "INSERT INTO claims (user_id, merchant, amount, note, status) "
        "VALUES (?,?,?,?,'pending')",
        (session.get("uid"), request.form.get("merchant"),
         request.form.get("amount"), request.form.get("note")))
    db().commit()
    return redirect(url_for("index"))


@app.route("/receipt")
def receipt():
    import re
    from flask import send_from_directory

    if "uid" not in session:
        return redirect(url_for("login"))

    name = request.args.get("f", "")

    # Accept only filenames such as claim-1.txt.
    match = re.fullmatch(r"claim-([1-9][0-9]{0,17})\.txt", name)
    if match is None:
        return "Not found", 404

    claim_id = int(match.group(1))

    row = db().execute(
        "SELECT user_id FROM claims WHERE id = ?",
        (claim_id,)
    ).fetchone()

    if row is None:
        return "Not found", 404

    if row["user_id"] != session["uid"]:
        return "Forbidden", 403

    receipts_folder = os.path.join(app.root_path, "receipts")
    filename = f"claim-{claim_id}.txt"

    return send_from_directory(receipts_folder, filename)


@app.route("/export")
def export():
    import csv
    import io
    import re

    if "uid" not in session:
        return redirect(url_for("login"))

    month = request.args.get("month", "2026-09")
    if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month):
        return "Invalid month. Use YYYY-MM.", 400

    rows = db().execute(
        """SELECT id, merchant, amount, note, status
           FROM claims WHERE user_id = ? ORDER BY id""",
        (session["uid"],)
    ).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "merchant", "amount", "note", "status"])

    def safe_cell(value):
        text = "" if value is None else str(value)
        if text.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + text
        return text

    for row in rows:
        writer.writerow([
            row["id"],
            safe_cell(row["merchant"]),
            row["amount"],
            safe_cell(row["note"]),
            row["status"],
        ])

    file_data = io.BytesIO(output.getvalue().encode("utf-8-sig"))
    response = send_file(
        file_data,
        mimetype="text/csv",
        as_attachment=True,
        download_name=f"expenses-{month}.csv",
    )
    response.headers["Cache-Control"] = "no-store"
    return response

@app.route("/prefs", methods=["POST"])
def prefs():
    import json

    if "uid" not in session:
        return redirect(url_for("login"))

    blob = request.form.get("prefs", "")
    if len(blob) > 500:
        return "Preferences too large", 400

    try:
        data = json.loads(blob)
    except (ValueError, RecursionError):
        return "Invalid preferences", 400

    # Accept a small dictionary of short text settings only.
    if not isinstance(data, dict) or len(data) > 10:
        return "Invalid preferences", 400

    for key, value in data.items():
        if (
            not isinstance(key, str)
            or not 1 <= len(key) <= 30
            or not isinstance(value, str)
            or len(value) > 100
        ):
            return "Invalid preferences", 400

    session["prefs"] = data
    return redirect(url_for("index"))


@app.route("/admin/users")
def admin_users():
    if "uid" not in session:
        return redirect(url_for("login"))

    user = db().execute(
        "SELECT role FROM users WHERE id = ?",
        (session["uid"],)
    ).fetchone()

    if user is None or user["role"] != "admin":
        return "Forbidden", 403

    rows = db().execute(
        "SELECT id, username, name, role FROM users"
    ).fetchall()

    return render_template("admin.html", users=rows)



if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
