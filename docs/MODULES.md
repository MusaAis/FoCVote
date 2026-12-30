# Modules

Business rules are in `services.py`; views stay thin. `models.py` is data, `forms.py` input checks, `urls.py` addresses. Every member should be able to explain their own module.

## accounts/
Voter list, users, sign-up, codes, login and profile.

| File | What it does |
|---|---|
| `apps.py` | App settings for accounts. |
| `forms.py` | Forms for accounts. |
| `management/commands/seed_demo.py` | python manage.py seed_demo: load FAKE data for development. |
| `middleware.py` | Only accept traffic from the proxy, and keep pages out of caches. |
| `models.py` | Users, the eligible voter list and one-time codes. |
| `services.py` | Business rules for accounts: sign-up, codes, limits and CSV import. |
| `tests.py` | Phase 1 tests: home page, seed data and the secrecy rules. |
| `urls.py` | URLs for sign-up, login, profile and the committee's voter and account pages. |
| `views.py` | Views for accounts. Rules live in services.py. |

**Questions**
1. **Why is the code stored hashed?** Someone who reads the database cannot use it. It also expires in 10 minutes and allows 5 tries.
2. **What stops a stranger signing up?** The number must be on the voter list and not already registered. Anyone who knows a listed, unused number could still register it, which is a known limit.
3. **How is password guessing slowed?** 5 failures for one account lock it for 10 minutes; there is also a higher limit per network address.
4. **Why does sign-up not say a number is wrong?** So the page cannot be used to find out who has an account.
5. **Why is there a custom user model?** Students log in with a registration number, not a username.

## elections/
Elections, positions, candidates and opening and closing polls.

| File | What it does |
|---|---|
| `apps.py` | App settings for elections. |
| `forms.py` | Forms for elections, positions and candidates. |
| `models.py` | Elections, positions and candidates. |
| `services.py` | Business rules for elections: draft lock and poll control. |
| `urls.py` | Committee URLs for elections. |
| `views.py` | Committee pages for elections. Rules live in services.py. |

**Questions**
1. **Why can an election be edited only in draft?** Changing candidates after voting starts would change what people voted on.
2. **What must be true to open polls?** At least one position, two candidates for each, and an end time in the future.
3. **Why lock the row when opening?** So two requests cannot change the status at the same time.
4. **Who may open and close?** Only the chair; `chair_required` enforces it on the server.
5. **Do polls close by themselves?** Voting stops at the end time, but the chair changes the status.

## voting/
The ballot and the one-vote rule.

| File | What it does |
|---|---|
| `apps.py` | App settings for voting. |
| `forms.py` | Empty placeholder. |
| `models.py` | Who voted (VoteStatus) is kept fully apart from what was chosen (Ballot). |
| `services.py` | The one-vote rule. |
| `urls.py` | Voter URLs. |
| `views.py` | Voter pages: dashboard, ballot, review, confirmation. |

**Questions**
1. **How is double voting stopped?** One transaction checks `VoteStatus` while holding a lock, and a unique constraint backs it up.
2. **Why can nobody see who you voted for?** `Ballot` has no user column; `VoteStatus` records only that you voted.
3. **Why random ids on ballots?** Counting numbers would reveal the order of voting.
4. **Why store only the date on a ballot?** An exact time could be matched to the time in `VoteStatus`.
5. **What does `transaction.atomic` do?** Everything is saved together or nothing is.

## results/
Turnout, tally, publishing, export and the audit log.

| File | What it does |
|---|---|
| `apps.py` | App settings for results. |
| `forms.py` | Empty placeholder. |
| `middleware.py` | Record the committee's changes. |
| `models.py` | The append-only audit log. |
| `services.py` | Turnout, tally and the audit log. |
| `signals.py` | Record logins and failed logins. |
| `urls.py` | Result URLs. |
| `views.py` | Turnout, results, publishing, export and the audit log. |

**Questions**
1. **When are counts visible?** To the committee and agents after closing, and to voters after publishing.
2. **Why can the audit log not be edited in the app?** `AuditLog.save` and `delete` refuse changes, so the record stays honest.
3. **What is never logged?** A voter's choices.
4. **Can the database itself be changed?** Yes, by anyone with server access. Compare the tally with turnout.
5. **Why recount from ballots instead of keeping totals?** A stored total could drift or be changed on its own.

## agents/
Candidates' agents: assignment, desk, reports and sign-off.

| File | What it does |
|---|---|
| `apps.py` | App settings for candidates' agents. |
| `context.py` | Tell the menu whether to show the agent desk. |
| `models.py` | Candidates' agents (the observers), their reports and their count sign-off. |
| `services.py` | Rules for agents. |
| `tests.py` | Agents: who may be one, what they see and what they can do. |
| `urls.py` | Agent URLs. |
| `views.py` | The agent desk, and the committee's page for accrediting agents. |

**Questions**
1. **Why does the admin not create a password for an agent?** An agent uses their own student account.
2. **Why can a candidate not be an agent?** An agent watches on the candidate's behalf and must be a different person.
3. **What does 'ballots in the box' show?** That the number of ballots equals the number of voters marked.
4. **Does a dispute stop publishing?** No. It is recorded and shown, and the committee decides.
5. **Why are reports never edited?** They are evidence.

## committee/
Appointments, the chair, conflicts, permissions and system pages.

| File | What it does |
|---|---|
| `apps.py` | App settings for the committee and system administration. |
| `context.py` | Tell templates which powers the visitor has, so menus show only usable links. |
| `forms.py` | Forms for system administration. |
| `management/commands/createsysadmin.py` | python manage.py createsysadmin: the one account that appoints the committee. |
| `models.py` | Who sits on the Electoral Committee. |
| `permissions.py` | One decorator per power. Every protected view uses one of these. |
| `services.py` | Rules for committee appointments, the chair and conflicts of interest. |
| `testing.py` | Accounts that the tests need. |
| `tests.py` | Who can do what, the chair rules, conflicts, the command and the data migration. |
| `urls.py` | Committee and system administrator URLs. |
| `views.py` | Committee dashboard and system administrator pages. |

**Questions**
1. **Why is a committee member not a separate account?** They stay voters; an active `CommitteeMember` row adds the powers and `removed_at` takes them away without losing history.
2. **How is there only one chair?** `set_chair` locks the rows and demotes before promoting; a unique `chair_slot` column makes the database refuse a second.
3. **Why not a conditional unique constraint?** MySQL does not support it.
4. **Why can the system administrator not run elections?** Separation of duties: the application gives no one both jobs. Server access is still powerful, so restrict it.
5. **What stops a candidate joining the committee?** `conflict_of` checks unpublished elections; the candidate form and agent rule check the other direction.

## Other folders
`config/` settings and URL map; `templates/` pages; `static/` styles, scripts, images; `tests/` tests across apps; `deploy/` server and Vercel scripts.
