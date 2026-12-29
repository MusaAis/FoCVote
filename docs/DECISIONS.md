# Decisions

- Django 5.2 LTS.
- The built-in Django admin site is not enabled. We build our own admin pages, so ballots cannot be edited there.
- Ballot and BallotChoice use random UUID ids, so ids cannot be matched to voting order. SQLite still keeps a hidden insert order; use MySQL for real elections.
- `cast_at` stores the date only.
- Time zone is Africa/Lagos.
- Voting records use PROTECT, so an election with votes cannot be deleted by accident.
- django-axes is left for Phase 2 to decide.
- `seed_demo` reads the demo password from `.env`, so none is stored in the code.
