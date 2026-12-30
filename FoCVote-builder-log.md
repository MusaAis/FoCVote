# FoCVote builder log

Read this before building. Add to it after every build. Last updated: 30 December 2026.

## 1. Rules for the builder

1. Read this file and `docs/BUILD_PROMPT.md` first, then the code you will change. Do not rebuild finished work.
2. Check the latest `main` before starting. The repository wins over any older copy of a document.
3. Write simple, commented code that a student can explain. Business rules go in `services.py`, views stay thin.
4. Each module keeps its own folder. No new JavaScript framework, REST API, Docker or Bootstrap.
5. Every new rule gets a test. All tests must pass before delivery.
6. Never link a ballot to a voter. Never show vote counts before polls close.
7. The administrator never sets another person's password.
8. No secrets or real student data in the repository.
9. Deliver each build as one complete `.patch` file that applies to the current `main`.
10. Say what was not tested.
11. After each build update this file: what was built, decisions, what is next. Update the proposal, architecture and build prompt only if something in them changed.

## 2. The system as built

Django 5.2 LTS, MySQL 8 (SQLite for development), Django templates with our own CSS and plain JavaScript.
Live at https://focvote-fud.vercel.app, which forwards to Django on the team's Ubuntu VM (gunicorn, nginx, certbot).

| Folder | What it does |
|---|---|
| `accounts/` | Voter list (CSV upload, add, edit, delete), sign-up with emailed code, login with lockout, password reset, profile, email change, account disable |
| `elections/` | Elections, positions and candidates; editing only in draft; open and close polls |
| `voting/` | Dashboard, ballot, review, confirm, one vote per voter in one transaction, receipt |
| `results/` | Turnout, tally, publish, CSV export, print page, append-only audit log |
| `agents/` | Candidates' agents: accreditation, agent desk, reports, replies, result sign-off |
| `config/` | Settings from `.env`, URLs |
| `deploy/` | Server setup and update scripts, Vercel forwarding (`deploy/vercel/`) |

### Who can do what

| Role | Can |
|---|---|
| Voter | Sign up, see countdowns, vote once per election, see published results |
| Candidate's agent (a voter with an accreditation) | Also: watch turnout and ballots in the box, report concerns, see the count after closing, accept or dispute once |
| Administrator | Manage voters, accounts, elections and agents; answer reports; open, close and publish; read the audit log |

### Election life cycle

Draft, open (manual), closed (manual), published (manual). Voting is allowed only while open and between the start and end times.

## 3. Build history

| Date | Build |
|---|---|
| 29 Dec | Phase 1: project, models, home page, demo seed |
| 29 Dec | Phase 2: accounts, voter list, codes, login, user management |
| 29 Dec | Phase 3: elections, poll control, email change, deploy scripts, Vercel forwarding |
| 29 Dec | Redesign in NACOS green |
| 29 Dec | Phases 4 and 5: voting, results, audit log |
| 29 Dec | Phases 6 and 7: error pages, security hardening, proxy secret, checklist |
| 30 Dec | Restored the earlier design; fixed the Vercel 404 |
| 30 Dec | Agents, live turnout, countdowns, smoother pages (this patch) |

### Latest build in detail

**Agents (replaces observer accounts)**
- The admin assigns a registration number from the voter list to a candidate under **Agents**. The student uses their own sign-up and password, and can be assigned before signing up.
- One agent per candidate. A student acts for one candidate per election. A candidate cannot be an agent. Changes stop when polls close.
- Agent desk: countdown, turnout by level, ballots in the box against voters marked, reports, the count after closing, one signature.
- The admin answers each report once. Reports are never edited.
- Migration `accounts 0003` disables the old observer accounts. Migration `agents 0001` adds the three tables.

**Turnout**
- Countdown, progress bar, level breakdown, ballot check. Refreshes every 15 seconds and pauses after 10 idle minutes.

**Countdowns for voters**
- Dashboard: before opening, while open (also after voting) and after time runs out. Also on the ballot, review and receipt pages.
- A draft election is announced to voters when its start time is in the future and every position has at least two candidates.

**Smoothness**
- Page cross-fade, touch feedback, a spinner and double-tap block on form buttons, no pop-in on the home cards, steadier background animation, plain colours for the home glow.

**Checks:** 37 automated tests pass on SQLite.

## 4. Decisions

The full list is in `docs/DECISIONS.md`. The ones that matter most:

| Decision | Why |
|---|---|
| Own admin pages, Django admin off | Nobody can edit ballots there |
| Ballots have random ids and a date only | Voting order cannot be matched to voters |
| Agents are voters with an accreditation, not a separate role | No password made by the admin, and agents keep their vote |
| **A dispute does not block publishing.** It is recorded and shown | The committee decides what to do; the system keeps the evidence |
| Results pages show how many agents accepted or disputed | Voters can see that a count was questioned |
| Turnout re-reads the page, no API | Keeps the project simple |

## 5. Known limits

- The "candidate cannot be an agent" check needs the candidate's registration number to be filled in.
- Anyone who knows a listed registration number can register it with their own email.
- Database or server access can change data.
- Polls do not open or close by themselves.

## 6. What is next

1. Apply the latest patch and run the tests on MySQL.
2. On real phones and a laptop: check every page, the home page glow, and the agent flow.
3. Mock election on the deployed server with a hand count.
4. Phase 8: `README.md`, `docs/USER_GUIDE.md`, `docs/ARCHITECTURE.md`, `docs/MODULES.md`.
5. Before a real election: follow "Before a real election" in `docs/SECURITY_CHECKLIST.md`.
