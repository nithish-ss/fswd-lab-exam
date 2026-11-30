# FSWD Practical Exam - Combined Deployment (Q1 + Q2 in ONE Django project)

One Django project, **two apps**, one database, one login, one admin site - so both exam questions can be
live at the same time on a **single free PythonAnywhere web app**.

| | Question 1 | Question 2 |
|---|---|---|
| Title | Campus Event & Workshop Portal | Community Library & Book Exchange Hub |
| App folder | `workshops/` | `books/` |
| Live URL | `https://YOURNAME.pythonanywhere.com/workshops/` | `https://YOURNAME.pythonanywhere.com/books/` |
| Front door | `https://YOURNAME.pythonanywhere.com/` (hub page with a card for each) | |
| Admin (both) | `https://YOURNAME.pythonanywhere.com/admin/` | |

Stack: Python · Django 5.2 LTS · HTML5 · CSS3 · SQLite · Django ORM · Pillow. No other packages.

---------------------------------------------------------------------

## 1. URL map

| Workshops (Q1) | Books (Q2) |
|---|---|
| `/workshops/` home | `/books/` home |
| `/workshops/browse/` paginated catalogue (5 per page) | `/books/browse/` paginated catalogue (5 per page) |
| `/workshops/new/` create | `/books/add/` create |
| `/workshops/<id>/` detail · `/edit/` · `/delete/` | `/books/<id>/` detail · `/edit/` · `/delete/` · `/inquire/` |
| `/workshops/proposals/new/` · `/workshops/proposals/` | `/books/my-shelf/` |
| `/workshops/signup/` `/login/` `/logout/` `/profile/` `/profile/edit/` | `/books/signup/` `/login/` `/logout/` `/profile/` `/profile/edit/` |

`/` = hub page, `/admin/` = Django admin for both apps.

---------------------------------------------------------------------

## 2. How the two apps were combined (viva cheat-sheet)

The two projects were first built separately, so they used the same names for many things. Each clash was fixed
like this:

| Clash | Problem | Fix | Where to look |
|---|---|---|---|
| URL names `home`, `login`, `logout`, `signup`, `profile`, `profile_edit` | `reverse('login')` would be ambiguous | Each app has `app_name` (a **namespace**): `{% url 'books:login' %}`, `{% url 'workshops:login' %}`. The project mounts them with `include()` under `/books/` and `/workshops/` | `*/urls.py`, `exam_hub/urls.py` |
| Template names `base.html`, `home.html`, `partials/*`, `registration/*`, `404.html` | Django would load whichever it finds first, so one app would show the other's layout | Templates live in `<app>/templates/<app>/...`; every `extends` / `include` uses the full path, e.g. `{% extends 'books/base.html' %}`. Only `landing.html`, `404.html`, `500.html` are project-level | `*/templates/`, `templates/` |
| Static files `css/style.css`, `js/app.js` | `collectstatic` would keep only one copy | Moved to `<app>/static/<app>/css|js`; templates use `{% static 'books/css/style.css' %}` | `*/static/` |
| Two `Profile` models, both `related_name="profile"` on `User` | Django system check **fields.E304 / E305** (reverse accessor clash) | `related_name="workshop_profile"` and `"book_profile"`. A `post_save` signal in each app creates *its* profile for every new user | `*/models.py`, `*/signals.py` |
| Login / logout redirects | One `LOGIN_URL` cannot send visitors to the right app | Each app's views use `login_required(login_url='books:login')`; `LoginView` / `LogoutView` get `next_page='books:home'`. `?next=` is honoured. `LOGIN_URL` in settings is only a fallback | `*/views.py`, `*/urls.py` |
| Uploads | Both apps saved into `media/` | Separate sub-folders: `media/workshops/profile_photos/`, `media/books/avatars/`, `media/books/covers/` (`upload_to` in the models) | `*/models.py` |
| Migrations | Two independent initial migrations | Fresh `0001_initial` per app; tables are `workshops_*` and `books_*`, so there are no collisions. One `migrate` does everything | `*/migrations/` |
| Management command `seed_demo` in both apps | One would hide the other | Renamed: `seed_workshops` and `seed_books` | `*/management/commands/` |
| Shared authentication | - | One `auth_user` table and one session cookie, so **one login works in both apps** (log in at `/books/`, then open `/workshops/new/` without logging in again) | `exam_hub/settings.py` |
| Admin | - | Both apps register their models on the one `admin.site`; the index shows a **Workshops** section and a **Books** section | `*/admin.py` |

Note: each app has its own profile (workshop **photo**, book **avatar**). They are separate on purpose, because each
question is marked separately and stays self-contained. Signing up in one app creates both empty profiles.

**Ownership rules (as per the question papers)**
* Q2 - **owner-only**: only the user who listed a book can edit or delete it (even staff cannot from the site; admins moderate in `/admin/`).
* Q1 - the owner edits/deletes their own workshops; **staff (coordinators)** can manage all workshops.

---------------------------------------------------------------------

## 3. Run locally (Windows)

Open **PowerShell** or **Command Prompt** in this folder (`Combined_Deployment`):
```bat
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_workshops
python manage.py seed_books
python manage.py runserver
```
Open http://127.0.0.1:8000/

* If PowerShell says *"running scripts is disabled"*: run `Set-ExecutionPolicy -Scope Process Bypass` once, then `venv\Scripts\Activate.ps1` - or just use Command Prompt (`cmd`).
* `seed_workshops` / `seed_books` are **optional**: they add 12 sample records each (so pagination has 3 pages) and demo users:
  `coordinator / Coord@12345` (staff), `student / Student@12345`, `demo_owner / Owner@12345`, `demo_reader / Reader@12345`.
  On the **live** site, delete or change the passwords of these demo users in `/admin/` afterwards.

Run the automated tests (52 tests: 12 Q1 + 14 Q2 + 26 integration):
```bat
python manage.py test
```

---------------------------------------------------------------------

## 4. Git: commit incrementally and push to GitHub

This folder is its own repository. **Nothing has been committed or pushed for you** - run these yourself.
Set your name/email once, then commit in logical steps so the history reads like real development:

```bat
git init -b main
git config user.name  "Your Name"
git config user.email "you@example.com"

git add .gitignore requirements.txt manage.py exam_hub/__init__.py exam_hub/settings.py exam_hub/settings_production.py exam_hub/urls.py exam_hub/views.py exam_hub/wsgi.py exam_hub/asgi.py
git commit -m "Initialise combined Django project with settings, namespaced URL routing and WSGI"

git add templates/ static/
git commit -m "Add hub landing page, 404/500 pages and landing stylesheet"

git add workshops/__init__.py workshops/apps.py workshops/models.py workshops/validators.py workshops/signals.py workshops/migrations/
git commit -m "Add workshops app models, image validators, profile signal and migrations"

git add workshops/forms.py workshops/views.py workshops/urls.py
git commit -m "Add workshops forms, CRUD/proposal/auth views with pagination and namespaced URLs"

git add workshops/templates/ workshops/static/
git commit -m "Add workshops templates and navy/indigo stylesheet (namespaced paths)"

git add workshops/admin.py workshops/management/ workshops/tests.py
git commit -m "Add workshops admin, seed_workshops command and tests"

git add books/__init__.py books/apps.py books/models.py books/validators.py books/signals.py books/migrations/
git commit -m "Add books app models, ISBN and image validators, profile signal and migrations"

git add books/forms.py books/views.py books/urls.py
git commit -m "Add books forms, CRUD/inquiry/auth views with owner-only checks and pagination"

git add books/templates/ books/static/
git commit -m "Add books templates and green library stylesheet (namespaced paths)"

git add books/admin.py books/management/ books/tests.py
git commit -m "Add books admin, seed_books command and tests"

git add exam_hub/tests.py media/.gitkeep
git commit -m "Add integration tests: namespaces, shared login, redirects, uploads, admin"

git add README.md
git commit -m "Add README with local setup, Git and PythonAnywhere deployment steps"

git status
git log --oneline
```
`git status` should say *nothing to commit, working tree clean*.

**Push to GitHub**
1. GitHub -> **New repository**, name e.g. `fswd-exam-live`, set it to **Public** (simplest for PythonAnywhere), leave it **empty** (no README / .gitignore / licence) -> *Create*.
2. ```bat
   git remote add origin https://github.com/GITHUB_USER/fswd-exam-live.git
   git push -u origin main
   ```
3. When asked for a password, GitHub needs a **Personal Access Token**, not your account password:
   GitHub -> Settings -> Developer settings -> Personal access tokens -> *Tokens (classic)* -> Generate new token -> tick `repo` -> copy it and paste it as the password.

`db.sqlite3`, `media/` uploads, `staticfiles/` and `venv/` are in `.gitignore`: they are never pushed, so a later
`git pull` on PythonAnywhere never overwrites your live database or uploaded images.

---------------------------------------------------------------------

## 5. Deploy on PythonAnywhere (ONE free web app, both questions)

Replace `YOURNAME` with your PythonAnywhere username and `GITHUB_USER` with your GitHub username everywhere.

> **Free-account facts to keep in mind** (checked against PythonAnywhere's current help pages when this guide was written - re-check on the site if something differs):
> * 1 web app only - that is why this combined project exists.
> * Free accounts can reach GitHub only over **HTTPS** (no SSH) - use `https://github.com/...` clone URLs.
> * A free web app **expires** if you do not extend it - currently after **1 month**. Open the **Web** tab and click the extend / *"Run until ..."* button **shortly before your exam evaluation** and note the date.

### Step 1 - Get the code onto PythonAnywhere
Dashboard -> **Consoles** -> **Bash**:
```bash
cd ~
git clone https://github.com/GITHUB_USER/fswd-exam-live.git Combined_Deployment
cd Combined_Deployment
ls          # you should see manage.py, requirements.txt, exam_hub, workshops, books ...
```
The project folder is now `/home/YOURNAME/Combined_Deployment` (the folder that contains `manage.py`).
(If the repo is private, use your Personal Access Token as the password.)

### Step 2 - Virtual environment and packages
Django 5.2 needs Python **3.10 or newer**. See which versions the console has, then pick one (3.12 shown):
```bash
ls /usr/bin/python3*
mkvirtualenv exam-env --python=python3.12
pip install -r requirements.txt
python -c "import django, PIL; print(django.get_version(), PIL.__version__)"
```
The prompt starts with `(exam-env)`. In any later console run `workon exam-env` first.

### Step 3 - Database, static files, admin user
```bash
cd ~/Combined_Deployment
python manage.py migrate
python manage.py collectstatic --noinput
mkdir -p media
python manage.py createsuperuser
python manage.py seed_workshops        # optional: 12 sample workshops
python manage.py seed_books            # optional: 12 sample books
```
* `migrate` creates `db.sqlite3` inside the project folder (it persists on PythonAnywhere's disk).
* `collectstatic` copies every app's CSS/JS (and the admin's) into `/home/YOURNAME/Combined_Deployment/staticfiles`.
* The seed commands add demo users with known passwords - change or delete them in `/admin/` after the demo.

### Step 4 - Create the web app
**Web** tab -> **Add a new web app** -> *Next* -> **Manual configuration** (NOT "Django") -> choose the **same Python version as in Step 2** -> *Next*.

On the web app's page set:

| Field | Value |
|---|---|
| Source code | `/home/YOURNAME/Combined_Deployment` |
| Working directory | `/home/YOURNAME/Combined_Deployment` |
| Virtualenv | `/home/YOURNAME/.virtualenvs/exam-env` |

### Step 5 - WSGI file
On the Web tab click the **WSGI configuration file** link (`/var/www/YOURNAME_pythonanywhere_com_wsgi.py`).
**Delete everything** and paste exactly this (change `YOURNAME` and the secret key):
```python
import os
import sys

path = '/home/YOURNAME/Combined_Deployment'
if path not in sys.path:
    sys.path.insert(0, path)

os.environ['DJANGO_SETTINGS_MODULE'] = 'exam_hub.settings_production'
os.environ['DJANGO_SECRET_KEY'] = 'PASTE-A-LONG-RANDOM-STRING-HERE'
os.environ['DJANGO_ALLOWED_HOSTS'] = 'YOURNAME.pythonanywhere.com'

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```
Generate the secret in the Bash console and paste it in:
```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```
Save. The secret lives only in this server-side file, never in Git. `exam_hub/settings_production.py` sets
`DEBUG = False`, reads the secret and allowed host from these variables, trusts your `https://` origin for CSRF and
enables secure cookies.

### Step 6 - Static and media mappings
Web tab -> scroll to **Static files** -> add two rows:

| URL | Directory |
|---|---|
| `/static/` | `/home/YOURNAME/Combined_Deployment/staticfiles` |
| `/media/` | `/home/YOURNAME/Combined_Deployment/media` |

### Step 7 - HTTPS and reload
Web tab: switch **Force HTTPS** to *Enabled*, then press the green **Reload** button.
(Secure cookies mean login only works on the `https://` address.)

### Step 8 - Verify (do this before telling anyone the URL)
Open each of these and check it loads with styling:

1. `https://YOURNAME.pythonanywhere.com/` - hub page with two cards
2. `/workshops/` and `/workshops/browse/` - workshop catalogue, 5 per page, Next/Previous work
3. `/books/` and `/books/browse/` - book catalogue, 5 per page
4. Sign up at `/books/signup/` with a small PNG avatar -> `/books/profile/` shows it
5. While still logged in, open `/workshops/new/` - no second login needed (shared auth)
6. `/admin/` -> log in with your superuser -> see **Workshops** and **Books** sections
7. Visit `/books/browse/?page=999` -> last page shown, no error

Quick check from the Bash console (optional): `python manage.py check --deploy --settings=exam_hub.settings_production`
needs the two environment variables; if you run it, only two advisory warnings about HSTS and SSL redirect are expected
(the SSL redirect is handled by the *Force HTTPS* switch).

### Updating the live site later
```bash
cd ~/Combined_Deployment
git pull
workon exam-env
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
```
then press **Reload** on the Web tab.

### Troubleshooting
* **"Something went wrong" / error page** -> Web tab -> **Error log** link shows the Python traceback.
* **No CSS / unstyled pages** -> `/static/` mapping wrong, or `collectstatic` not run. Re-run it and Reload.
* **Uploaded images give 404** -> `/media/` mapping wrong, or `media/` folder missing (`mkdir -p media`).
* **DisallowedHost** -> `DJANGO_ALLOWED_HOSTS` in the WSGI file must equal `YOURNAME.pythonanywhere.com` exactly.
* **KeyError: 'DJANGO_SECRET_KEY'** -> the `os.environ[...]` lines are missing from the WSGI file.
* **CSRF verification failed / cannot log in** -> use the `https://` address, and check the allowed host above.
* **ModuleNotFoundError: No module named 'exam_hub'** -> the `path = ...` line in the WSGI file is wrong, or Source code is not `/home/YOURNAME/Combined_Deployment`.
* **ModuleNotFoundError: django / PIL** -> the Virtualenv field is wrong, or `pip install -r requirements.txt` was run outside `(exam-env)`.
* **`git clone` fails with 403 / "Network is unreachable"** -> use the `https://` URL, not `git@github.com:...` (free accounts cannot use SSH).
* **Site disappeared after a while** -> the free web app expired; Web tab -> extend / *Run until ...* button.

---------------------------------------------------------------------

## 6. Project map

```
Combined_Deployment/
  manage.py  requirements.txt  .gitignore  README.md
  exam_hub/                project package
    settings.py              development settings (both apps installed)
    settings_production.py   DEBUG=False, secret + hosts from the environment, secure cookies
    urls.py                  "/" hub, /admin/, /workshops/ -> workshops.urls, /books/ -> books.urls
    views.py                 hub landing view     tests.py  integration tests
    wsgi.py  asgi.py
  templates/                 landing.html, 404.html, 500.html  (project-level only)
  static/site/landing.css    hub page styles
  workshops/                 QUESTION 1 app
    models.py forms.py views.py urls.py admin.py validators.py signals.py tests.py
    templates/workshops/...  static/workshops/{css,js}/...   migrations/  management/commands/seed_workshops.py
  books/                     QUESTION 2 app
    models.py forms.py views.py urls.py admin.py validators.py signals.py tests.py
    templates/books/...      static/books/{css,js}/...        migrations/  management/commands/seed_books.py
  media/                     uploads (not in Git)      staticfiles/   created by collectstatic (not in Git)
```
