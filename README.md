# FoCVote

Online voting for Faculty of Computing association elections.

## Setup on Windows

1. Install Python 3.12 from python.org (tick **Add Python to PATH**).
2. Open Command Prompt in this folder and run:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

3. Open `.env` in Notepad. Set `SECRET_KEY` and `DEMO_PASSWORD`.
4. Run:

```
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

5. Open http://127.0.0.1:8000. Run tests with `python manage.py test`.

The demo administrator is `ADMIN001`. Observers are candidates’ agents: assign a demo voter under **Agents**.

## Using MySQL 8 (optional)

In MySQL, create the database and a user:

```
CREATE DATABASE focvote CHARACTER SET utf8mb4;
CREATE USER 'focvote'@'localhost' IDENTIFIED BY 'your-password';
GRANT ALL ON focvote.* TO 'focvote'@'localhost';
GRANT ALL ON test_focvote.* TO 'focvote'@'localhost';
```

Then set `DB_ENGINE=mysql` and `DB_PASSWORD` in `.env`, and run step 4 again.

## Setup on Ubuntu (Oracle Cloud VM)

On the server, in the folder holding the zip:

```
sudo apt update
sudo apt install -y python3-venv python3-dev build-essential pkg-config default-libmysqlclient-dev unzip
unzip FoCVote-phase1.zip
cd voting-system
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
nano .env    # set SECRET_KEY and DEMO_PASSWORD
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py seed_demo
python manage.py test
python manage.py runserver 127.0.0.1:8000
```

To view it, run this on your own computer, then open http://127.0.0.1:8000:

```
ssh -L 8000:127.0.0.1:8000 ubuntu@YOUR_SERVER_IP
```

This development server is not for public use, so do not open port 8000 to the internet.
