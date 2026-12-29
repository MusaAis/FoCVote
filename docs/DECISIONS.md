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
