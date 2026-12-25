# Vulnerable Flask Lab 🔓

![Python](https://img.shields.io/badge/python-3.9%2B-blue?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/flask-3.0-black?logo=flask&logoColor=white)
![Streamlit](https://img.shields.io/badge/streamlit-1.36%2B-FF4B4B?logo=streamlit&logoColor=white)
![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)
![Status](https://img.shields.io/badge/status-educational%20only-orange)
![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)

A tiny, **intentionally vulnerable** Flask application paired with a
standalone Python scanner/exploit script **and** an interactive **Streamlit
dashboard** — built to demonstrate both sides of web security: writing the
vulnerability, and finding, proving, and verifying fixes for it.

This project contains two deliberate, classic vulnerabilities:

| Vulnerability | Location | Root cause |
|---|---|---|
| SQL Injection (SQLi) | `POST /login` | Username/password are concatenated directly into a raw SQL string |
| Stored Cross-Site Scripting (XSS) | `GET/POST /guestbook` | Comment text is inserted into HTML without escaping |

> ⚠️ **This app is deliberately insecure.** It is for local learning and
> portfolio/demo purposes only. See [Disclaimer](#-disclaimer--legal) below.

---

## 📁 Project structure

```text
vulnerable-flask-lab/
├── app/
│   ├── app.py                # the vulnerable Flask app
│   ├── init_db.py            # creates/resets the SQLite database (app/lab.db)
│   └── requirements.txt
├── exploit/
│   ├── .streamlit/
│   │   └── config.toml       # Streamlit theme defaults (dark mode)
│   ├── dashboard.py          # interactive Streamlit scanner dashboard
│   ├── scanner.py            # detects + exploits both bugs (CLI & module)
│   └── requirements.txt      # requests>=2.31.0, streamlit>=1.36.0
├── .gitignore
├── LICENSE
└── README.md
```
git clone https://github.com/pahan-hettiarachchi/vulnerable-flask-lab.git
cd vulnerable-flask-lab
---

## 🚀 Quick start

### 1. Run the vulnerable app

In your first terminal:

```bash
cd app
python -m venv venv
# Windows (PowerShell): .\venv\Scripts\Activate.ps1
# Windows (CMD):        venv\Scripts\activate
# macOS / Linux:        source venv/bin/activate

pip install -r requirements.txt
python init_db.py       # creates app/lab.db with seed users + comments
python app.py           # starts on [http://127.0.0.1:5000]
```

Leave this running.

### 2. Set up the `exploit/` environment

In a second terminal:

```bash
cd exploit
python -m venv venv
# Windows (PowerShell): .\venv\Scripts\Activate.ps1
# Windows (CMD):        venv\Scripts\activate
# macOS / Linux:        source venv/bin/activate

pip install -r requirements.txt
```

### 3. Run the scanner (CLI or Dashboard)

#### Option A — Interactive Streamlit Dashboard *(recommended for demos)*

```bash
streamlit run dashboard.py
```

*(If PowerShell blocks `Activate.ps1`, run `.\venv\Scripts\python.exe -m streamlit run dashboard.py` directly.)*

This opens **`http://localhost:8501`**, where you can check app status,
select scan modes, inspect captured evidence safely, reset the database,
and export scan reports.

#### Option B — Command-Line Scanner

```bash
python scanner.py
```

By default it targets `http://127.0.0.1:5000` and runs both checks. Example
flags:

```bash
python scanner.py --only sqli      # just the SQL injection check
python scanner.py --only xss       # just the XSS check
python scanner.py --target [http://127.0.0.1:5000](http://127.0.0.1:5000)
```

Both the CLI and dashboard **refuse to target anything other than localhost**
(`127.0.0.1`, `localhost`, or `::1`) over `http://` or `https://` unless
you explicitly override the safety lock (`--i-know-what-im-doing` or the
dashboard's authorization checkbox) — see [Disclaimer](#-disclaimer--legal).

---

## 📊 Scanner dashboard features

`exploit/dashboard.py` provides a safe UI wrapper around `scanner.py`
without modifying the vulnerable target app:

- **Live target status** — sidebar health indicator (`APP ONLINE` / `APP OFFLINE`)
  plus localhost URL validation that disables **Run Scan** for non-local targets
  unless explicitly authorized.
- **Scan mode selector** — run `Both (SQLi + XSS)`, `SQLi only`, or `XSS only`.
- **Summary metric cards** — top-row status cards for `SQLi Detected`,
  `SQLi Exploited`, `XSS Detected`, and `XSS Exploited` with color-coded
  `VULNERABLE`, `NOT DETECTED`, and `SKIPPED` badges.
- **Detailed evidence tabs** — HTTP status codes, payloads sent, extracted
  database error / HTML snippets, and side-by-side **Vulnerable vs. Fixed**
  code comparisons.
- **Safe payload display** — all captured HTML and `<script>` responses are
  rendered strictly inside read-only `st.code()` blocks (never
  `unsafe_allow_html=True`), so stored XSS payloads never execute inside the
  dashboard.
- **Before / After history & export** — stores scans in session state to
  compare vulnerable vs. patched runs, with one-click **JSON** and **CSV**
  downloads.
- **One-click lab reset** — **Reset Lab DB (`init_db.py`)** clears stored
  XSS test comments from `app/lab.db` directly from the sidebar, alongside
  **Clear Scan History**.
- **Light & dark mode** — ships with a dark theme in
  `exploit/.streamlit/config.toml`; switch themes anytime via
  **⋮ → Settings → Theme**.

---

## 🐛 Vulnerability 1: SQL Injection

`app/app.py` builds the login query like this:

```python
query = (
    "SELECT id, username, is_admin FROM users "
    f"WHERE username = '{username}' AND password = '{password}'"
)
```

Because user input is spliced directly into the query string, an attacker
can close the string early and inject their own SQL. Submitting:

- **Username:** `admin' --`
- **Password:** *(anything)*

turns the query into:

```sql
SELECT id, username, is_admin FROM users WHERE username = 'admin' --' AND password = '...'
```

The `--` comments out the rest of the line, so the password check never
executes, and the attacker is logged in as `admin`.

**The fix:** use parameterized queries so user input is always treated as
data, never as part of the SQL syntax:

```python
cur.execute(
    "SELECT id, username, is_admin FROM users WHERE username = ? AND password = ?",
    (username, password),
)
```

## 🐛 Vulnerability 2: Stored XSS

`app/app.py` renders guestbook comments by directly interpolating the
stored text into HTML:

```python
comments_html += f"<strong>{author}</strong><p>{comment_body}</p>"
```

There's no escaping, so a comment like:

```html
<script>alert(document.cookie)</script>
```

is stored in the database and then served back as live, executable HTML to
every visitor of `/guestbook` — a **stored XSS** vulnerability. In a real
attack this could be used to steal session cookies, perform actions as the
victim, or redirect them to a phishing page.

**The fix:** use Jinja2 templates (`render_template`/`render_template_string`),
which autoescape HTML by default, or manually escape with
`markupsafe.escape()` before interpolating user data into HTML.

---

## 🔍 What the scanner does

`exploit/scanner.py` uses `requests` to act as an attacker/pentester
against the running app. It works both as a standalone CLI script and as
an importable module (`run_scan()`) returning structured results for the
dashboard:

1. **Target normalization & safety lock** — strips whitespace/trailing
   slashes, enforces `http://` or `https://`, applies a 5-second request
   timeout, and blocks non-local hosts by default.
2. **SQLi detection** — sends a baseline bogus login, then a single-quote
   probe (`a'`), and checks specifically whether a raw database error leaks
   back (avoiding false positives on patched apps that reject invalid
   logins normally).
3. **SQLi exploitation** — if detected, submits `admin' --` and confirms
   it results in an authenticated admin session. Otherwise, skips the
   exploit step.
4. **XSS detection** — posts a comment containing `<b>xsscheck-...</b>`,
   then checks whether it comes back raw (vulnerable) or HTML-escaped
   (safe).
5. **XSS exploitation** — if detected, posts a harmless `<script>` payload
   that sets `document.title` and confirms it is stored and served back
   unescaped.

---

## ✅ Testing & verifying fixes

Always enter the **base URL** (`http://127.0.0.1:5000`), not a sub-route
like `/login`, in the **Target URL** field:

| Case | Target URL | Expected result |
|---|---|---|
| Vulnerable scan | `http://127.0.0.1:5000` | `APP ONLINE`; all 4 checks `True` / `VULNERABLE` |
| Safety lock check | `http://example.com` or `http://127.0.0.1.example.com` | Warning shown; **Run Scan** disabled |
| Invalid scheme / missing scheme | `ftp://127.0.0.1:5000` or `127.0.0.1:5000` | Warning shown; **Run Scan** disabled |
| Closed local port | `http://127.0.0.1:5999` | `APP OFFLINE`; connection error shown on scan |
| Patched app check | `http://127.0.0.1:5000` *(after fixing `app/app.py`)* | `NOT DETECTED` badges; exploit steps skipped |

To verify live XSS execution after running a scan, open
`http://127.0.0.1:5000/guestbook` in your browser — the tab title will
change to `XSS-xsspoc-...`. Click **Reset Lab DB (`init_db.py`)** in the
dashboard sidebar (or re-run `python app/init_db.py`) to restore the clean
seed database.

---

## 📝 Notes & repo hygiene

- The lab seeds plaintext credentials (`alice`, `bob`, `admin`) and runs
  Flask with `debug=True` and a hardcoded `secret_key` strictly for local
  teaching; in real applications, hash passwords (e.g., `werkzeug.security`),
  disable debug mode, and load secrets from environment variables.
- Make sure `.gitignore` excludes `venv/`, `exploit/venv/`, `app/lab.db`,
  and `__pycache__/` before pushing to GitHub.

---

## 🎯 Why this project

This repo is meant to show, in one small codebase:

- An understanding of **how** these vulnerabilities actually occur in code
  (not just the names "SQLi" and "XSS").
- An understanding of how an attacker **finds and proves** these bugs exist.
- Awareness of the **correct fix** and how to verify remediation in a
  reproducible **before → after** workflow.

It's deliberately small and readable rather than feature-complete — the
point is the vulnerability pattern, not the app.

---

## ⚠️ Disclaimer & legal

This project is for **educational use on your own local machine only**.

- Do **not** deploy this app on a public server or any network you don't
  fully control.
- Do **not** run `scanner.py` or `dashboard.py` against systems you do not
  own or do not have explicit written authorization to test. Doing so may
  be illegal under computer-crime laws in your jurisdiction (e.g. the CFAA
  in the US, the Computer Misuse Act in the UK, and equivalents elsewhere).
- The author provides this code "as is" for learning purposes and accepts
  no liability for misuse. See [LICENSE](LICENSE).

---

## 📄 License

Released under the [MIT License](LICENSE).
