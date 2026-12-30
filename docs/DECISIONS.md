# Decisions

- Django 5.2 LTS.
- The built-in Django admin site is not enabled. We build our own admin pages, so ballots cannot be edited there.
- Ballot and BallotChoice use random UUID ids, so ids cannot be matched to voting order. SQLite still keeps a hidden insert order; use MySQL for real elections.
- `cast_at` stores the date only.
- Time zone is Africa/Lagos.
- Voting records use PROTECT, so an election with votes cannot be deleted by accident.
- django-axes is left for Phase 2 to decide.
- `seed_demo` reads the demo password from `.env`, so none is stored in the code.
- Phase 2: login and code limits use Django's file cache instead of django-axes.
- Phase 2: an account with no password yet is "pending" and may sign up again to fix a mistyped email.
- Phase 2: sign-up shows one general error, so it does not reveal who is registered.
- Phase 2: audit logging is added with the audit log in Phase 5.
- Known risk: anyone who knows a listed reg_no can register it with their own email.
- Hosting: Django and MySQL run on the team's Ubuntu VM; a .vercel.app address forwards to it.
- Phase 3: polls are opened and closed by hand. Scheduled open/close and per-election eligibility are not built.
- `max_choices` is stored and fixed at 1.
- Phase 4: the receipt is the ballot's random token, shown once. Someone with both database access and a voter's receipt could find that ballot.
- Phase 5: admin changes are logged by a small middleware (path only); eligible voters means everyone on the voter list.
- Observers are candidates' agents: one per candidate, accredited by registration number from the voter list. The administrator never sets their password, and agents keep their vote.
- A candidate cannot be an agent, and one student cannot act for two candidates in one election. The candidate check relies on the candidate's registration number being filled in.
- Agents are locked once polls close. They then see the count and accept or dispute it once. A dispute is recorded and shown; it does not block publishing.
- Old password-based observer accounts are disabled by migration accounts 0003.
- Live turnout re-reads the page every 15 seconds and pauses after 10 idle minutes, so the inactivity logout still works.
- Confirmed: a disputed count does not block publishing; it is recorded and shown.
- Voters see countdowns, and a ready draft with a future start time is announced to them as coming soon.

## Roles (30 December 2026)
- Migration: every old administrator became a committee member and a voter account; the oldest became chair. No system administrator is created automatically.
- Migrated accounts that are not on the voter list cannot vote. Replace them with appointed students.
- One chair is enforced with a unique `chair_slot` column, because MySQL has no conditional unique constraints.
- A removed member who is appointed again reuses their row; the audit log keeps the history.
- A chair can be removed only when no election is open or closed, so there can be a time with no chair. Polls cannot be opened then.
- The committee cannot disable a committee member's account, which would remove their powers without the system administrator.
- The conflict rule covers every unpublished election; the design file says the same.
- `seed_demo` still takes its password from `.env`, so no password is in the repository.
- `createsuperuser` is switched off; use `createsysadmin`.
