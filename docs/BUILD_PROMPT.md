# BUILD PROMPT: Secure Web-Based Online Voting System (Faculty of Computing)

> **How to use this file (for the team, not for the agent):** give this whole file to your AI coding agent (for example Claude Code) in an empty project folder. Work phase by phase: tell the agent "Do Phase 1", review it, commit it to GitHub from your own account, then continue. Keep the AI usage log it creates, because we must acknowledge AI use in our report. Everyone who owns a module must read and understand its code before presenting it.

---

## 0. Your role and the situation

You are a senior full-stack developer building a complete, working web application for a university course project (FUD-CSC323, Agile Development Team Project). The team is 15 students, mostly beginners, and the lecturer allows AI assistance. Therefore:

- Write **simple, readable, well-commented code** that beginners can understand and explain.
- Keep each module in **separate files and folders** so different students can own different modules.
- Prefer clear and boring solutions over clever ones.
- Never invent features outside this document. If something is unclear, make the simplest sensible choice and note it in `docs/DECISIONS.md`.
- Build in the **phases** below. At the end of each phase, stop, summarise what you did, list how to run and test it, and wait for the next instruction.

## Current state (30 December 2026)

**Roles changed:** the Administrator below is now split into a System Administrator and an Electoral Committee (chair and members). Where this file says "admin" about election work, read "committee"; only the chair opens, closes and publishes. `docs/PERMISSIONS.md` wins over this file on roles.

Read `docs/FoCVote-builder-log.md` first and update it after every build.

**Phases**
- [x] 1 Foundation
- [x] 2 Accounts (with email change)
- [x] 3 Elections (manual open and close)
- [x] 4 Voting
- [x] 5 Results and audit
- [x] 6 Polish and mobile (live turnout, countdowns and smooth page changes added since)
- [x] 7 Security and hardening
- [x] 8 Documentation and handover

**Also done**
- [x] Candidates' agents (`agents/` app): accreditation, agent desk, reports, result sign-off. Replaces password-based observer accounts
- [x] Deployed: Django + MySQL on an Ubuntu VM (gunicorn, nginx, certbot); focvote-fud.vercel.app forwards to it (the Vercel project's Root Directory must be `deploy/vercel`)
- [x] Gmail SMTP sends the codes (settings in `.env` on the server)
- [x] Design follows github.com/MusaAis/MusaAli in NACOS green; own CSS, no Bootstrap (keep `static/css/style.css` classes)

Phases 1 to 7 passed tests on MySQL 8; the agent and turnout changes are tested on SQLite only. A mock election on real phones remains. Do not rebuild finished phases. All phases are written; next is the mock election in `docs/testing/MOCK_ELECTION.md`.

## 1. Project summary

Build a **secure web-based online voting system** for **Faculty of Computing association elections**. Eligible students vote from a phone or laptop. Results are counted automatically when polls close.

**Users**

| User | What they do |
|---|---|
| Voter (student) | Sign up with registration number and personal email, verify with a one-time code, set a password, log in, vote once per election, see published results |
| Administrator (electoral committee) | Upload the voter list, manage elections, positions and candidates, open and close polls, publish results, view audit logs |
| Observer (candidate's agent) | One accredited student per candidate. Watches turnout and the ballot count, reports concerns, sees the count after polls close and accepts or disputes it |

## 2. Technology (use exactly this)

- **Language and framework:** Python 3 with Django (latest LTS version)
- **Database:** MySQL 8 (use `mysqlclient`). Also support SQLite through an environment variable so developers without MySQL can still run the project
- **Frontend:** Django templates with HTML, CSS and plain JavaScript. No Bootstrap (own stylesheet). Mobile first
- **Other packages (keep to a minimum):** `python-dotenv`, `Pillow` (candidate photos), optional `django-axes` (login attempt limits)
- **Email:** Django's SMTP email backend, configured by environment variables. In development use the console email backend so codes print in the terminal
- **No** JavaScript frameworks, no REST API layer, no Docker required

## 3. Project structure

```
voting-system/
  manage.py
  config/               (settings.py, urls.py, wsgi.py)
  accounts/             (custom user, voter list, sign-up, OTP, login, password reset, profile)
  elections/            (elections, positions, candidates, poll control, admin pages)
  voting/               (ballot, one-vote rule, voting status)
  results/              (turnout, tally, publish, export, audit log, dashboards)
  agents/               (candidates' agents, reports, sign-off)
  templates/            (base.html plus one folder per app)
  static/               (css/, js/, images/)
  tests/                (automated tests, or tests.py in each app)
  docs/                 (ARCHITECTURE.md, DECISIONS.md, AI_USAGE_LOG.md, USER_GUIDE.md)
  requirements.txt
  .env.example
  .gitignore
  README.md
```

Each app contains `models.py`, `views.py`, `forms.py`, `urls.py`, `services.py` (business rules go here, not in views) and `tests.py`.

## 4. Database design

Use these tables (Django models). Add sensible indexes and constraints.

| Table | Key fields | Notes |
|---|---|---|
| VoterList | reg_no (unique), full_name, level | Eligible students uploaded by admin. Normalise reg_no (trim, uppercase) |
| User (custom) | reg_no (unique, used as username), email (unique), password (hashed), role (voter, admin), is_active, created_at | Custom user model with `USERNAME_FIELD = reg_no` |
| OTPCode | user, code_hash, purpose (signup, reset, email), expires_at, attempts, used | Store the code **hashed** |
| Election | title, description, start_time, end_time, status (draft, open, closed, published) | |
| Position | election, title | `max_choices` field, fixed at 1 |
| Candidate | position, full_name, reg_no (optional), manifesto, photo (optional) | |
| VoteStatus | user, election, voted_at | **UNIQUE(user, election)**. Records THAT a user voted |
| Ballot | election, ballot_token (random), cast_at (date only or rounded to the hour) | **No user field. Ever** |
| BallotChoice | ballot, position, candidate (null = abstain) | |
| Agent | candidate (unique), reg_no, assigned_at | Matched to a voter account by reg_no |
| Report | election, candidate, user, text, reply, created_at | Agent's concern and the committee's answer |
| SignOff | election, candidate, user, accepted, reason | **UNIQUE(election, candidate)** |
| AuditLog | user (nullable), action, details, ip_address, created_at | Append-only |

**Secrecy rule (critical):** nothing in `Ballot` or `BallotChoice` may link to a user, and timestamps must not allow matching a ballot to a `VoteStatus` row. The admin panel must **not** allow editing or deleting ballots or ballot choices.

## 5. Functional requirements by module

### 5.1 accounts

1. **Voter list management (admin):** upload CSV (columns `reg_no,full_name,level`), preview, import, add one, edit, delete. Reject duplicates and bad rows with clear messages
2. **Sign-up:** student enters reg_no and personal email. Check the reg_no is in VoterList and not already registered. Check the email is not used. Create an inactive account and send a 6-digit one-time code
3. **OTP verification:** code valid 10 minutes, maximum 5 attempts, resend allowed after 60 seconds, stored hashed, single use
4. **Set password:** after OTP, the student sets a password (minimum 8 characters, not equal to reg_no, not too common). Then the account becomes active
5. **Login / logout:** reg_no and password. Limit failed attempts (lock for 10 minutes after 5 failures). Session expires after 30 minutes of inactivity
6. **Forgot password:** reg_no leads to a code sent to the registered email, then a new password
7. **Profile:** view details, change password, change email (current password plus a code sent to the new address)
8. **Admin user management:** list and search voters, disable or enable an account. The admin never creates a password for an agent

### 5.2 elections

1. **Election CRUD:** create, view, edit, delete. Editing and deleting only while status is `draft`
2. **Position CRUD** and **Candidate CRUD** inside an election (photo optional)
3. **Poll control:** admin can open (draft to open) and close (open to closed). Once open, structure is locked. Optional automatic open and close using the start and end times
4. **Validation:** an election needs at least one position, and each position at least two candidates, before it can be opened

### 5.2b agents (the observers)

1. **Accreditation (admin):** assign one agent per candidate by registration number from the voter list. No password is set by the admin; the agent signs up like any student and keeps their vote
2. **Limits:** a candidate cannot be an agent; a student acts for one candidate per election; no changes after polls close
3. **Agent desk:** countdown, turnout, ballots in the box against voters marked
4. **Reports:** agent records a concern while polls are open or closed (not yet published); admin replies; reports are never edited
5. **Sign-off:** after polls close the agent sees the count for their position and accepts or disputes it once (reason required to dispute)

### 5.3 voting

1. **Voter dashboard:** lists elections with status and whether this voter has voted
2. **Countdowns:** voters see the time to opening and closing, also after voting

2b. **Ballot page:** for an open election, show each position with its candidates (radio buttons) and an abstain option
3. **Review and confirm page:** show the choices; confirm submits, back goes to edit. After confirmation nothing can be changed
4. **One-vote rule:** implement in `voting/services.py` using one database transaction (`transaction.atomic`) that: locks and checks `VoteStatus`, saves `Ballot` and `BallotChoice` rows, creates `VoteStatus`, then commits. Also enforce the DB unique constraint. If anything fails, roll back everything
5. **Checks on every vote:** logged in, active, role is voter, on the voter list, election is open and within time, has not voted
6. **Confirmation page:** shows "Your vote has been recorded" with a random receipt code that does not reveal the choices

### 5.4 results

1. **Turnout:** counts and percentage voted versus eligible, visible to admin and accredited agents during voting, live with a countdown. **Never show vote counts before polls close**
2. **Tally:** count `BallotChoice` per candidate per position after the election is closed
3. **Publish:** admin publishes (closed to published). Then voters can see results (agents see the count from closing)
4. **Export:** results as CSV and a print-friendly page
5. **Audit log page (admin, read-only):** logins, failed logins, voter list changes, election changes, poll open and close, publish. Never log a voter's choices
6. **Admin dashboard:** cards for registered voters, voted, turnout, and status of each election

## 6. Pages (URL map)

| Area | Pages |
|---|---|
| Public | home, sign-up, verify code, set password, login, forgot password, reset |
| Voter | dashboard, ballot, review, confirmation, results, profile |
| Admin | dashboard, voter list (upload and manage), users, agents, elections, positions, candidates, poll control, publish, audit log |
| Candidate's agent | agent desk, results |
| Errors | custom 403, 404, "election closed" |

Role checks on every view (use decorators or mixins). A voter must never reach admin URLs, even by typing the address.

## 7. Security requirements

- Passwords only with Django's salted hashing. OTP codes hashed
- CSRF tokens on every form. Template auto-escaping on. Validate all input
- Django ORM only (no raw SQL with string building)
- Secrets (secret key, database password, email password) only in environment variables, never in the repository. Provide `.env.example`
- `DEBUG=False` for production settings, with `ALLOWED_HOSTS` from the environment
- Secure session and CSRF cookies, HTTP-only, and HTTPS redirect when `DEBUG=False`
- Rate limit login, OTP and password reset
- Do not reveal whether an account exists in error messages where possible
- Use **only fake test data**. Never real student data

## 8. User interface requirements

- Mobile-first, clean and simple. A voter should finish voting in about two minutes
- One shared `base.html` layout with a navigation bar that changes by role
- Clear success and error messages (Django messages framework)
- Forms show field errors next to the field
- Accessible: labels on all inputs, good contrast, keyboard friendly
- Consistent look across all pages

## 9. Build phases (do one at a time)

### Phase 1: Foundation
- Create the project, apps, settings (environment-based), `.gitignore`, `.env.example`, `requirements.txt`
- Database config for MySQL and SQLite fallback
- Custom user model, all models and migrations
- `base.html`, static files, home page, navigation
- `README.md` with beginner-friendly setup steps for Windows
- `seed_demo` management command: creates 1 admin, 1 observer, 30 fake voters in VoterList, 1 sample election with 3 positions and 2 to 3 candidates each
- **Done when:** `python manage.py migrate`, `seed_demo` and `runserver` work and the home page opens

### Phase 2: Accounts
- Voter list upload and management, sign-up, OTP, set password, login, logout, forgot and reset password, profile, admin user management
- Tests: OTP expiry, OTP attempts, duplicate sign-up, reg_no not on list, login lockout
- **Done when:** a seeded voter can sign up, verify (code in console), log in, and an admin can manage the list

### Phase 3: Elections
- Election, position and candidate CRUD with validation, poll open and close, role-protected admin pages
- Tests: cannot edit after open, cannot open with fewer than two candidates per position
- **Done when:** an admin can fully set up and open an election

### Phase 4: Voting
- Dashboard, ballot, review, confirm, one-vote transaction, status, receipt
- Tests: first vote succeeds, second vote blocked, vote on closed election blocked, simulated simultaneous double submit results in exactly one vote, ballots contain no user link
- **Done when:** a voter votes once and cannot vote again

### Phase 5: Results and audit
- Turnout, tally, publish, CSV export, print page, audit log, dashboards, observer pages
- Tests: counts hidden before close, tally matches a known set of ballots, observer is read-only
- **Done when:** a full election runs from setup to published results

### Phase 6: Polish and mobile
- Improve layout and styling on phone and laptop, custom error pages, empty states, consistent messages
- **Done when:** every page looks good at 375 px wide and on a laptop

### Phase 7: Security and hardening
- Review every item in section 7, fix gaps, set production settings, check that admin cannot edit ballots, check direct URL access by wrong roles, run all tests
- Write `docs/SECURITY_CHECKLIST.md` listing each control and where it is implemented
- **Done when:** all tests pass and the checklist is complete

### Phase 8: Documentation and handover
- `README.md` (setup, run, seed, test, deploy), `docs/ARCHITECTURE.md` (short overview and folder map), `docs/USER_GUIDE.md` (voter and admin steps), `docs/DECISIONS.md`, `docs/AI_USAGE_LOG.md`
- A short **module guide** in `docs/MODULES.md`: for each app, list its files, what each file does, and 5 questions a student could be asked about it
- Deployment notes for a free Python host with MySQL and HTTPS (for example PythonAnywhere)
- **Done when:** a beginner can clone the repo and run the project by following the README

## 10. Coding rules

1. Keep functions short and give them clear names
2. Comment the **why**, and add a docstring to every function and class
3. Business rules live in `services.py`, views stay thin
4. No copy-pasted large code blocks from unknown sources. Use only standard Django features and the allowed packages
5. Every new rule gets at least one test. Use Django's test framework
6. Do not add features that are not in this document
7. Format code consistently (PEP 8)
8. Never print or log passwords, OTP codes (except the console email backend in development) or voter choices

## 11. Working rules

- Work **one phase at a time**. At the end of each phase, report:
  1. What was built (files and features)
  2. How to run and test it
  3. Anything you were unsure about
  4. Suggested commit message
- Append an entry to `docs/AI_USAGE_LOG.md` after every phase: date, phase, what the AI generated, what the humans must review
- If a requirement conflicts or is missing, choose the simplest sensible option and record it in `docs/DECISIONS.md`
- Do not remove or rewrite earlier phases unless there is a bug. Fix bugs with small changes
- Never include real credentials

## 12. Final acceptance checklist

- [ ] Project runs from a fresh clone by following the README
- [x] Admin uploads a voter list, creates an election, positions and candidates, opens polls
- [x] A student signs up with reg_no and email, verifies the code, sets a password and logs in
- [x] A voter votes once, sees a receipt, and cannot vote again
- [x] Ballots contain no link to voters 
- [x] Turnout visible during voting; results hidden until published
- [x] Admin closes polls, results are tallied, published and exported
- [x] A candidate's agent sees turnout and the count, can report and sign, and cannot change the election
- [x] Audit log records key actions and cannot be edited
- [ ] Wrong roles cannot open other roles' pages
- [x] All automated tests pass (SQLite, current features only)
- [ ] Pages work on phone and laptop
- [ ] Docs complete: README, ARCHITECTURE, USER_GUIDE, DECISIONS, MODULES, SECURITY_CHECKLIST, AI_USAGE_LOG

## 13. Start now

Help run the mock election and fix what it finds. Do not add features unasked.
