# FoCVote

Online voting for Faculty of Computing association elections (FUD-CSC323). Django, MySQL 8 (SQLite for development), plain HTML, CSS and JavaScript.

| Read | For |
|---|---|
| [docs/USER_GUIDE.md](docs/USER_GUIDE.md) | Using the system, by role |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Design and folder map |
| [docs/MODULES.md](docs/MODULES.md) | Each app and questions to revise |
| [docs/PERMISSIONS.md](docs/PERMISSIONS.md) | Who can do what |
| [docs/testing/MOCK_ELECTION.md](docs/testing/MOCK_ELECTION.md) | Testing with students |

## Run it on Windows

1. Install Python 3.12 from python.org (tick **Add Python to PATH**) and Git.
2. In Command Prompt:

```
git clone https://github.com/MusaAis/FoCVote.git
cd FoCVote
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

3. Open `.env` in Notepad. Set `SECRET_KEY` (any long random text) and `DEMO_PASSWORD` (12 characters or more).
4. Run:

```
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

5. Open http://127.0.0.1:8000.

On Ubuntu or macOS use `source .venv/bin/activate` and `cp .env.example .env`. If `mysqlclient` fails to install on Ubuntu, first run `sudo apt install python3-dev build-essential pkg-config libmysqlclient-dev`.

## Demo accounts (local use only)

All use your `DEMO_PASSWORD`.

| Login | Who |
|---|---|
| `sysadmin` | System administrator |
| `DEMO/CSC/001` | Committee chair |
| `DEMO/CSC/002`, `DEMO/CSC/003` | Committee members |

Sign up any other number from `DEMO/CSC/004` to `030`. With the default settings the emailed code is printed in the terminal.

## Run the tests

```
python manage.py test
```

## Use MySQL 8 (optional)

```
CREATE DATABASE focvote CHARACTER SET utf8mb4;
CREATE USER 'focvote'@'localhost' IDENTIFIED BY 'your-password';
GRANT ALL ON focvote.* TO 'focvote'@'localhost';
GRANT ALL ON test_focvote.* TO 'focvote'@'localhost';
```

Set `DB_ENGINE=mysql` and `DB_PASSWORD` in `.env`, then migrate again.

## Deploy on an Ubuntu server (how the live site runs)

1. Clone the project on the server and run `bash deploy/setup_vm.sh`. It installs MySQL, gunicorn, nginx and an HTTPS certificate.
2. Put the SMTP settings in `.env` (see `.env.example`) and restart: `sudo systemctl restart focvote`.
3. Create the system administrator: `.venv/bin/python manage.py createsysadmin`.
4. For the `.vercel.app` address: create a Vercel project with **Root Directory** `deploy/vercel`, after putting your server's address in `deploy/vercel/vercel.json`.
5. Lock the server to that address with `bash deploy/lock_vercel.sh` and follow its three steps.

Update a running server with `bash deploy/update.sh`.

### Back up and restore

```
sudo mysqldump --single-transaction --no-tablespaces focvote > ~/focvote-backup.sql
sudo mysql focvote < ~/focvote-backup.sql    # restore: replaces the current data
```

Back up before polls open and after they close. Candidate photos are in `media/` and need copying separately.

## Deploy on a free Python host

The course brief suggests PythonAnywhere. Note that [free accounts created from January 2026 have no MySQL](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/), so MySQL needs a paid plan or an older account. These steps have not been tried by the team:

1. Clone the project in a console, make a virtual environment and install the requirements.
2. Create the MySQL database, then a `.env` with `DEBUG=False`, a new `SECRET_KEY`, `ALLOWED_HOSTS=yourname.pythonanywhere.com`, `CSRF_TRUSTED_ORIGINS=https://yourname.pythonanywhere.com`, the `DB_*` and `EMAIL_*` values, and `ORIGIN_SECRET` empty.
3. Run `migrate`, `collectstatic` and `createsysadmin`.
4. In the Web tab, point the WSGI file at `config.wsgi`, map the static and media folders, and turn on HTTPS.
5. Check that the host lets your account send email through your SMTP server.
