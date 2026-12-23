"""
app.py — INTENTIONALLY VULNERABLE Flask application.

This app exists to teach two classic web vulnerabilities:
  1. SQL Injection (SQLi)   -> /login
  2. Cross-Site Scripting (XSS) -> /guestbook

DO NOT deploy this app anywhere reachable from the internet, and do not
reuse this code in a real project. Every vulnerable line is marked with
a "VULNERABLE:" comment and paired with a note on the correct fix.

Run locally only:
    python init_db.py
    python app.py
Then open http://127.0.0.1:5000/
"""

import os
import sqlite3

from flask import Flask, request, g, redirect, url_for, session

DB_PATH = os.path.join(os.path.dirname(__file__), "lab.db")

app = Flask(__name__)
app.secret_key = "lab-only-not-secret"  # fine for a local teaching lab only


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


PAGE_WRAPPER = """
<!doctype html>
<html>
<head><title>{title}</title></head>
<body style="font-family: sans-serif; max-width: 700px; margin: 40px auto;">
<h1>Vulnerable Lab App</h1>
<nav>
  <a href="/">Home</a> |
  <a href="/login">Login (SQLi)</a> |
  <a href="/guestbook">Guestbook (XSS)</a>
</nav>
<hr>
{body}
</body>
</html>
"""


@app.route("/")
def index():
    body = """
    <h2>Welcome</h2>
    <p>This is a deliberately vulnerable Flask app for learning purposes.</p>
    <ul>
      <li><a href="/login">/login</a> — contains a SQL injection bug</li>
      <li><a href="/guestbook">/guestbook</a> — contains a stored XSS bug</li>
    </ul>
    """
    return PAGE_WRAPPER.format(title="Home", body=body)


# ---------------------------------------------------------------------------
# VULNERABILITY 1: SQL Injection
# ---------------------------------------------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        db = get_db()
        cur = db.cursor()

        # VULNERABLE: the username/password are concatenated directly into
        # the SQL string instead of being passed as bound parameters. An
        # attacker can close the string early and inject their own SQL,
        # e.g. username = "admin' --" to comment out the password check.
        #
        # THE FIX would be:
        #   cur.execute(
        #       "SELECT id, username, is_admin FROM users "
        #       "WHERE username = ? AND password = ?",
        #       (username, password),
        #   )
        query = (
            "SELECT id, username, is_admin FROM users "
            f"WHERE username = '{username}' AND password = '{password}'"
        )
        try:
            cur.execute(query)
            row = cur.fetchone()
        except sqlite3.OperationalError as e:
            row = None
            error = f"Database error: {e}"

        if row:
            session["user_id"] = row[0]
            session["username"] = row[1]
            session["is_admin"] = bool(row[2])
            return redirect(url_for("profile"))
        elif not error:
            error = "Invalid username or password."

    body = f"""
    <h2>Login</h2>
    {"<p style='color:red'>" + error + "</p>" if error else ""}
    <form method="post">
      <label>Username: <input name="username"></label><br><br>
      <label>Password: <input name="password" type="password"></label><br><br>
      <button type="submit">Log in</button>
    </form>
    <p style="color:#666; font-size: 0.9em;">
      Hint for the lab: this form builds its SQL query by string
      concatenation. Try a classic SQLi payload in the username field,
      such as <code>admin' --</code>, with any password.
    </p>
    """
    return PAGE_WRAPPER.format(title="Login", body=body)


@app.route("/profile")
def profile():
    if "user_id" not in session:
        return redirect(url_for("login"))
    body = f"""
    <h2>Profile</h2>
    <p>Logged in as <strong>{session['username']}</strong></p>
    <p>Admin: {session['is_admin']}</p>
    <p><a href="/logout">Log out</a></p>
    """
    return PAGE_WRAPPER.format(title="Profile", body=body)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# VULNERABILITY 2: Stored Cross-Site Scripting (XSS)
# ---------------------------------------------------------------------------
@app.route("/guestbook", methods=["GET", "POST"])
def guestbook():
    db = get_db()
    cur = db.cursor()

    if request.method == "POST":
        author = request.form.get("author", "anonymous")
        comment_body = request.form.get("body", "")
        cur.execute(
            "INSERT INTO comments (author, body) VALUES (?, ?)",
            (author, comment_body),
        )
        db.commit()

    cur.execute("SELECT author, body FROM comments ORDER BY id DESC")
    comments = cur.fetchall()

    # VULNERABLE: comment bodies are inserted into the HTML response
    # without any escaping. Flask/Jinja's autoescaping is bypassed here
    # because we build the HTML with plain Python string formatting
    # instead of render_template with an autoescaped template. This lets
    # an attacker store a <script> payload that runs in every visitor's
    # browser (stored XSS).
    #
    # THE FIX would be to use Jinja2's render_template / render_template_string
    # (which autoescapes by default) or to manually escape with
    # markupsafe.escape() before interpolating into HTML.
    comments_html = ""
    for author, comment_body in comments:
        comments_html += f"<div style='border:1px solid #ccc; padding:8px; margin:8px 0;'>"
        comments_html += f"<strong>{author}</strong><p>{comment_body}</p>"
        comments_html += "</div>"

    body = f"""
    <h2>Guestbook</h2>
    <form method="post">
      <label>Name: <input name="author"></label><br><br>
      <label>Comment:<br><textarea name="body" rows="3" cols="40"></textarea></label><br><br>
      <button type="submit">Post</button>
    </form>
    <p style="color:#666; font-size: 0.9em;">
      Hint for the lab: comments are rendered without escaping. Try posting
      a comment body like <code>&lt;script&gt;alert(document.cookie)&lt;/script&gt;</code>.
    </p>
    <h3>Comments</h3>
    {comments_html}
    """
    return PAGE_WRAPPER.format(title="Guestbook", body=body)


if __name__ == "__main__":
    if not os.path.exists(DB_PATH):
        print("Database not found — run `python init_db.py` first.")
    app.run(debug=True, host="127.0.0.1", port=5000)
