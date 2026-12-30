# AI usage log

## 2026-12-29: Phase 1 (Foundation)

- **AI (Claude) generated:** project structure, settings, models, hand-written initial migrations, templates, CSS, seed_demo, tests, README.
- **Not yet verified:** the code was not run (Django was unavailable to the AI).
- **Humans must review:** run the README steps and tests; check `makemigrations --check`; read the models and the secrecy rule.

## 2026-12-29: Phase 2 (Accounts)

- **AI (Claude) generated:** voter list pages, CSV import, sign-up, codes, login, reset, profile, user management, tests.
- **Verified:** Phase 1 tests passed on the team's server. Phase 2 was only syntax-checked by the AI.
- **Humans must review:** run the tests, try each page, read accounts/services.py and accounts/views.py.

## 2026-12-29: Phase 3 (Elections)

- **AI (Claude) generated:** election, position and candidate pages, poll control, email change, deploy script, tests.
- **Verified:** tests run by the AI on SQLite. MySQL, the VM script and Vercel were not tested.
- **Humans must review:** run the tests on MySQL, try each page on a phone, read elections/services.py and views.py.

## 2026-12-29: Phases 4 and 5 (Voting, results, audit)

- **AI (Claude) generated:** ballot and one-vote transaction, turnout, tally, publish, CSV, audit log, observer pages, tests.
- **Verified:** tests run by the AI on SQLite only.
- **Humans must review:** run tests on MySQL, hold a mock election, check the tally by hand, read voting/services.py.

## 2026-12-30: Verification of Phases 4 and 5

- **Verified by AI:** 23 tests on MySQL 8; a mock election over HTTPS (230 voters, double submits, polls closed mid-voting, tally matched an independent count); page screenshots at 375 px in Chromium.
- **Still for humans:** mock election on real phones against the deployed server, with a hand count.

## 2026-12-30: Phases 6 and 7

- **AI (Claude) generated:** error pages, results layout, dashboard states, proxy secret, rate-limit fixes, deploy scripts, tests, security checklist.
- **Humans must review:** accounts/middleware.py, deploy scripts, the checklist.

## 2026-12-30: Candidates' agents, live turnout, smoothness

- **AI (Claude) generated:** the agents app, agent desk and accreditation pages, live turnout with countdowns, page transitions, tests, document updates.
- **Verified:** tests and phone-width screenshots run by the AI on SQLite only.
- **Humans must review:** run the tests on MySQL, try the agent flow on real phones, read agents/services.py.
- Also in this build: voter countdowns and FoCVote-builder-log.md.

## 2026-12-30: System administrator and Electoral Committee

- **AI (Claude) generated:** the committee app, permission decorators, migrations, system and committee pages, `createsysadmin`, tests and documents.
- **Verified by the AI:** 54 tests on SQLite and MySQL 8; phone-width screenshots.
- **Humans must review:** committee/services.py and permissions.py, the migration on a copy of real data, and the manual role checks on the deployed server.

## 2026-12-30: Phase 8 documentation

- **AI (Claude) generated:** README, user guide, module guide, folder map, mock election plan and test voter file.
- **Humans must review:** follow the README on a team laptop; check the guide against the live screens; learn the module answers in your own words.

## 2026-12-30: usability fixes

- **AI (Claude) generated:** election setup page, account groups, election details, wording and README fixes, tests.
- **Humans must review:** add an election with pictures on a phone; run the tests on MySQL.
