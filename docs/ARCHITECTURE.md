<!-- From FoCVote-Architecture-and-Design.docx. Roles in detail: PERMISSIONS.md. -->

## Folder map

| Folder | Holds |
|---|---|
| `config/` | Settings and URL map |
| `accounts/`, `elections/`, `voting/`, `results/`, `agents/`, `committee/` | One module each, see MODULES.md |
| `templates/`, `static/` | Pages, styles, scripts |
| `tests/` | Tests across modules |
| `deploy/` | Server and Vercel scripts |
| `docs/` | These documents |

The full design follows.

System Architecture and Design: Online Voting System

FUD-CSC323 · Agile Development Team Project · Faculty of Computing

# 1. Overview

**What we are building:** a secure web application where registered Faculty of Computing students vote in association elections from their phone or laptop, and where results are counted automatically when polls close.

### Design goals

- **Secure:** only eligible students vote, each votes once, and nobody can see who voted for whom.

- **Separated duties:** the technical side and the election side are run by different people.

- **Simple:** built with languages we are taught (Python, HTML, CSS, JavaScript, SQL).

- **Modular:** split into modules so 15 people can work in parallel.

- **Mobile friendly:** most students will vote on a phone.

- **Auditable:** important actions are logged so disputes can be checked.

# 2. Requirements

## 2.1 Functional requirements

| **Module**                          | **What the system must do**                                                                                                                                                                         |
|-------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Voters and login                    | The committee uploads and manages the voter list; students sign up with registration number and personal email; verify by one-time code; set password; log in and out; reset password; view profile |
| Election management                 | The committee creates, views, edits and deletes elections, positions and candidates (while in draft); sets opening and closing times; the chair opens and closes polls and publishes results        |
| Voting                              | Show the ballot for open elections; let a voter pick one candidate per position; review and confirm; block a second vote; show own voting status                                                    |
| Results and audit                   | Count votes automatically; show live turnout and time remaining (not results) during voting; show results after publishing; keep read-only activity logs; export results as CSV or a printable page |
| Candidates’ agents                  | The committee accredits one agent per candidate from the voter list; agent desk with turnout; reports and replies; one signature accepting or disputing the count                                   |
| Committee and system administration | The system administrator appoints and removes committee members and the chair, and looks after the server, backups and settings                                                                     |

## 2.2 Non-functional requirements

| **Area**        | **Requirement**                                                                                                        |
|-----------------|------------------------------------------------------------------------------------------------------------------------|
| Security        | Passwords hashed, HTTPS, vote secrecy, one vote per voter, separation of duties, protection against common web attacks |
| Usability       | Works on small screens, a voter can finish in about two minutes, clear error messages                                  |
| Performance     | Pages load in under 3 seconds for about 500 voters, tallying finishes in seconds                                       |
| Maintainability | Modular code, consistent naming, comments, a README                                                                    |
| Reliability     | Database backup before the election, no data loss if the server restarts                                               |

## 2.3 Users and access levels

| **User**                     | **Access**                                                                                                                                                                                                                                                      |
|------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Voter                        | Own profile, ballot, own voting status, published results                                                                                                                                                                                                       |
| Candidate’s agent (observer) | A voter with an accreditation. Agent desk for the accredited election: countdown, turnout, ballots in the box, reports; the count after polls close; sign-off. Keeps their own voter account and vote                                                           |
| Electoral committee member   | A student appointed by the system administrator. Manages the voter list, voter accounts, elections, positions, candidates and agents; answers reports; sees turnout; exports results. Keeps their own voter account and vote. Cannot be a candidate or an agent |
| Committee chair              | One committee member chosen as the head. Everything a member does, plus opens and closes polls and publishes results                                                                                                                                            |
| System administrator         | A separate technical account, not on the voter list and not a voter. Runs the server, backups and settings; appoints and removes committee members and the chair; reads the audit log. Cannot run elections, see ballots or set anyone’s password               |

## 2.4 Who can do what

| **Action**                                                    | **Sys admin** | **Chair** | **Member** | **Agent**    | **Voter** |
|---------------------------------------------------------------|---------------|-----------|------------|--------------|-----------|
| Run the server, deployments, backups, settings                | Yes           | –         | –          | –            | –         |
| Appoint or remove committee members and the chair             | Yes           | –         | –          | –            | –         |
| Manage the voter list and voter accounts                      | –             | Yes       | Yes        | –            | –         |
| Create and edit elections, positions, candidates (draft only) | –             | Yes       | Yes        | –            | –         |
| Accredit or replace candidates’ agents                        | –             | Yes       | Yes        | –            | –         |
| Answer agents’ reports                                        | –             | Yes       | Yes        | –            | –         |
| Open polls, close polls, publish results                      | –             | Yes       | –          | –            | –         |
| See live turnout and ballots in the box                       | –             | Yes       | Yes        | Own election | –         |
| Report a concern and sign off the count                       | –             | –         | –          | Yes          | –         |
| Export results                                                | –             | Yes       | Yes        | –            | –         |
| See published results                                         | –             | Yes       | Yes        | Yes          | Yes       |
| Vote (own voter account)                                      | –             | Yes       | Yes        | Yes          | Yes       |
| Read the audit log                                            | Yes           | Yes       | –          | –            | –         |

**No one** can edit or delete a ballot or a vote status record from the system.

# 3. Architecture overview

The system uses a **three-layer architecture** built on Django’s Model-View-Template pattern.

| **Layer**          | **Responsibility**                                                                       | **Technology**                           |
|--------------------|------------------------------------------------------------------------------------------|------------------------------------------|
| Presentation layer | Pages, forms, buttons, styling, small browser scripts                                    | HTML, CSS, JavaScript (Django templates) |
| Application layer  | Business rules: sign-up, OTP, login, one-vote rule, tallying, role and permission checks | Python, Django (views, forms, services)  |
| Data layer         | Permanent storage of users, elections, ballots, committee appointments, logs             | MySQL                                    |

### Request flow (example: a voter confirms a ballot)

1.  The browser sends the ballot over HTTPS to the Django server.

2.  Django checks the session, the voter’s role and that the election is open.

3.  The voting service starts a database transaction.

4.  Inside the transaction it checks the voter has not voted, saves the anonymous ballot, marks the voter as voted, and commits.

5.  Django writes an audit log entry (action only, never the choice) and returns a confirmation page.

### Supporting services

- **Email service:** sends one-time codes (Django email backend with an SMTP account).

- **Static files:** CSS, JavaScript, images and fonts served by the web server.

- **Logging:** audit log in the database, error log in a file.

# 4. Technology stack

| **Item**        | **Choice**                                                                             | **Reason**                                                 |
|-----------------|----------------------------------------------------------------------------------------|------------------------------------------------------------|
| Language        | Python 3                                                                               | Taught at school, readable                                 |
| Framework       | Django                                                                                 | Built-in login sessions, password hashing, form protection |
| Database        | MySQL 8                                                                                | Taught at school, supports transactions                    |
| Frontend        | HTML, CSS, JavaScript (own stylesheet, no Bootstrap)                                   | Small, mobile first, smooth page changes                   |
| Email           | SMTP account (for example a project Gmail with an app password)                        | Sends one-time codes                                       |
| Version control | Git and GitHub                                                                         | Required by the course                                     |
| Agile board     | Trello                                                                                 | Required by the course                                     |
| Editor          | VS Code                                                                                | Free, common                                               |
| Local server    | Django development server with local MySQL (XAMPP)                                     | Easy for every laptop                                      |
| Demo hosting    | Team’s Ubuntu VM (gunicorn, nginx, HTTPS), with a .vercel.app address forwarding to it | Already deployed                                           |

# 5. Project structure

> voting-system/
>
> manage.py
>
> config/ settings, urls (secrets from environment)
>
> accounts/ voters, sign-up, OTP, login, voter list
>
> committee/ committee appointments, chair, system administration
>
> elections/ elections, positions, candidates, polls
>
> voting/ ballot, one-vote rule, voting status
>
> results/ tally, turnout, results, export, audit log
>
> agents/ candidates’ agents, reports, sign-off
>
> templates/ HTML pages (base plus one folder per app)
>
> static/ css, js, images, fonts
>
> tests/ automated tests
>
> deploy/ server and Vercel scripts
>
> docs/ report, user guide, diagrams
>
> README.md
>
> requirements.txt

Each Django app contains: models.py (data), views.py (page logic), forms.py (input checks), urls.py (web addresses), services.py (business rules), tests.py.

# 6. Modules and features in detail

## 6.1 Accounts module (voters and login)

| **Feature**              | **Details**                                                                                                               | **CRUD**                     |
|--------------------------|---------------------------------------------------------------------------------------------------------------------------|------------------------------|
| Voter list upload        | The committee uploads a CSV of eligible registration numbers (and optional names, level)                                  | Create, Read, Update, Delete |
| Sign-up                  | Student enters registration number and personal email; system checks the number is on the list and not already registered | Create                       |
| Email one-time code      | Six-digit code, valid for 10 minutes, maximum 5 attempts, resend after 60 seconds                                         | Create, Read                 |
| Set password             | Strength rules (minimum length, not the registration number)                                                              | Create                       |
| Login and logout         | Registration number and password, session timeout after inactivity                                                        | Read                         |
| Password reset           | New one-time code to the same email                                                                                       | Update                       |
| Profile                  | View own details, change password and email (with new code)                                                               | Read, Update                 |
| Voter account management | The committee searches, disables or removes a voter                                                                       | Read, Update, Delete         |

## 6.2 Elections module

| **Feature**  | **Details**                                                                        | **CRUD**                                        |
|--------------|------------------------------------------------------------------------------------|-------------------------------------------------|
| Election     | Title, description, start and end time, status (draft, open, closed, published)    | Create, Read, Update, Delete (only while draft) |
| Positions    | President, Secretary, and so on, inside an election                                | Create, Read, Update, Delete                    |
| Candidates   | Name, registration number, photo (optional), short manifesto, linked to a position | Create, Read, Update, Delete                    |
| Poll control | The chair opens and closes polls; locked once open                                 | Update                                          |
| Eligibility  | Which voters may vote in an election (all listed voters by default)                | Read, Update                                    |

## 6.3 Voting module

| **Feature**        | **Details**                                                                                                                  |
|--------------------|------------------------------------------------------------------------------------------------------------------------------|
| Ballot page        | Lists open elections, then positions and candidates, one choice per position, optional abstain                               |
| Review and confirm | Voter sees choices, confirms, and cannot edit after confirming                                                               |
| One-vote rule      | Checked and set inside one database transaction; a unique constraint also blocks a second vote                               |
| Voting status      | Voter sees “You have voted” with the time, never the choices                                                                 |
| Receipt (optional) | Random receipt code that proves a ballot was counted without revealing the choice                                            |
| Countdown          | Time to opening and closing, shown before and after voting; a ready election with a future start is announced as coming soon |

## 6.4 Results and audit module

| **Feature**         | **Details**                                                                                                                                                                         |
|---------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Turnout             | Number and percentage who voted, by level, with ballots in the box; visible to the committee and accredited agents; refreshes every 15 seconds with a countdown                     |
| Tally               | Counts ballots per candidate per position after polls close                                                                                                                         |
| Publish results     | The chair publishes; voters can then see the results. Agents see the count as soon as polls close                                                                                   |
| Export              | CSV and printable results page                                                                                                                                                      |
| Audit log           | Records logins, voter list changes, election changes, appointments, poll open and close, publish; read-only, no editing or deleting. Read by the chair and the system administrator |
| Committee dashboard | Summary cards: registered voters, voted, turnout, status of each election                                                                                                           |

## 6.5 Agents module (observers)

| **Feature**   | **Details**                                                                                                                                                                                                                                                                            |
|---------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Accreditation | A committee member assigns a registration number from the voter list to a candidate. One agent per candidate; a student acts for one candidate per election; candidates and committee members cannot be agents. No password is created by the committee. Changes stop when polls close |
| Agent desk    | Countdown to opening and closing, turnout, and a check that ballots in the box equal voters marked                                                                                                                                                                                     |
| Reports       | Agent records a concern while polls are open or awaiting publication; the committee replies; reports are never edited                                                                                                                                                                  |
| Sign-off      | After polls close the agent sees the count for their position and accepts or disputes it once, with a reason. A dispute is shown and recorded but does not block publishing                                                                                                            |

## 6.6 Committee and system administration module

| **Feature**               | **Details**                                                                                    | **CRUD**                                  |
|---------------------------|------------------------------------------------------------------------------------------------|-------------------------------------------|
| Appoint committee members | The system administrator picks registered student accounts and gives them the committee role   | Create, Read, Delete (remove appointment) |
| Appoint the chair         | Exactly one active chair at a time; the system administrator can change the chair              | Update                                    |
| Conflict rules            | A committee member cannot be a candidate or an agent in any election that is not yet published | Checked on every change                   |
| System dashboard          | Server status, backup reminder, list of committee members, recent audit entries                | Read                                      |
| Settings and backups      | Email settings, session timeout, database backup done on the server                            | Read, Update                              |

# 7. Database design

## 7.1 Tables

| **Table**         | **Key columns**                                                                                         | **Purpose**                                 |
|-------------------|---------------------------------------------------------------------------------------------------------|---------------------------------------------|
| voter_list        | id, reg_no (unique), full_name, level                                                                   | Eligible students uploaded by the committee |
| users             | id, reg_no (unique), email (unique), password_hash, role (voter, sysadmin), is_active, created_at       | Registered accounts                         |
| committee_members | id, user_id (unique), is_chair, appointed_by, appointed_at, removed_at                                  | Students who are on the committee           |
| otp_codes         | id, user_id, code_hash, purpose (signup, reset), expires_at, attempts, used                             | One-time codes                              |
| elections         | id, title, description, start_time, end_time, status                                                    | Elections                                   |
| positions         | id, election_id, title, max_choices                                                                     | Positions in an election                    |
| candidates        | id, position_id, full_name, reg_no, manifesto, photo                                                    | Candidates                                  |
| vote_status       | id, user_id, election_id, voted_at, UNIQUE(user_id, election_id)                                        | Records THAT a voter voted                  |
| ballots           | id, election_id, ballot_token (random), cast_at                                                         | One anonymous ballot, no user_id            |
| ballot_choices    | id, ballot_id, position_id, candidate_id (null for abstain)                                             | The choices on a ballot                     |
| audit_logs        | id, user_id, action, details, ip_address, created_at                                                    | Read-only activity record                   |
| agents            | id, candidate_id (unique), reg_no, assigned_at                                                          | Accredited agent of a candidate             |
| agent_reports     | id, election_id, candidate_id, user_id, text, reply, created_at                                         | Concerns and the committee’s answers        |
| agent_signoffs    | id, election_id, candidate_id, user_id, accepted, reason, created_at; UNIQUE(election_id, candidate_id) | Signature on the result sheet               |

## 7.2 Key relationships

- An election has many positions, and a position has many candidates.

- A ballot belongs to an election and has one choice per position.

- vote_status links a user to an election, but **never** to a ballot.

- ballots and ballot_choices have **no** user column, which protects secrecy.

- A candidate has at most one agent, matched to an account by registration number.

- A committee member is a normal voter account with one row in committee_members. Removing the row removes the powers.

## 7.3 Protecting secrecy

- Never store the user id on a ballot.

- Do not record the exact time on the ballot, or round it, so the order of votes cannot be matched to the order of vote_status rows.

- No page, for any role, can edit or delete ballots.

# 8. Voting process design

### Setting up the committee

1.  The technical team creates the system administrator account with a strong password.

2.  Students register as normal voters.

3.  The system administrator appoints the committee members and one chair from the registered students.

4.  The committee loads the voter list, creates the election and accredits the agents.

### Sign-up and login

1.  The committee uploads voter_list.

2.  Student enters registration number and personal email.

3.  System checks the number is in voter_list and not yet registered.

4.  System emails a one-time code; student enters it.

5.  Student sets a password; account becomes active.

6.  Student logs in with registration number and password.

### Casting a vote

1.  Check the user is logged in, active and has the voter role.

2.  Check the election is open (current time between start and end).

3.  Begin transaction.

4.  Lock and check vote_status for this user and election; stop if a row exists.

5.  Insert the ballot and its choices (no user id).

6.  Insert the vote_status row.

7.  Commit; if anything fails, roll back so nothing is half saved.

8.  Log the action and show the confirmation.

### Tallying

1.  The chair closes the polls (status becomes closed).

2.  System counts ballot_choices per candidate per position.

3.  The committee reviews reports and signatures, then the chair publishes (status becomes published).

### Watching a poll (candidates’ agents)

1.  A committee member accredits the agent before or during polls.

2.  Agent logs in with their own account and opens the agent desk.

3.  During voting they watch turnout and the ballot count, and report concerns.

4.  After polls close they see the count and accept or dispute it.

5.  The committee reviews reports and signatures, then the chair publishes.

# 9. Authentication and authorization

| **Topic**                    | **Design**                                                                                                                                                                              |
|------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Password storage             | Django’s salted password hashing, never plain text                                                                                                                                      |
| Sessions                     | Server-side sessions, cookie marked secure and HTTP-only, timeout after inactivity                                                                                                      |
| Login protection             | Lock for a few minutes after 5 failed attempts                                                                                                                                          |
| One-time codes               | Stored hashed, expire in 10 minutes, limited attempts                                                                                                                                   |
| Roles                        | Two account types: voter and system administrator. Committee member, chair and agent are voters with an appointment or accreditation. Each page checks the role before showing anything |
| System administrator account | Created by the technical team with a strong password, kept to one or two people. Not on the voter list and cannot vote. Never sets another person’s password                            |
| Separation of duties         | The system administrator cannot reach election pages. The committee cannot reach server pages. Only the chair opens, closes and publishes                                               |

# 10. Pages and screens

| **Area**             | **Pages**                                                                                                                       |
|----------------------|---------------------------------------------------------------------------------------------------------------------------------|
| Public               | Home, sign-up, verify code, set password, login, forgot password                                                                |
| Voter                | Dashboard (open elections and status), ballot, review and confirm, confirmation, results, profile                               |
| Committee member     | Dashboard, upload voter list, manage voters, manage elections, positions, candidates, agents and their reports, turnout, export |
| Chair only           | Open and close polls, publish results, audit log                                                                                |
| Candidate’s agent    | Agent desk (countdown, turnout, reports, count, sign-off), results page                                                         |
| System administrator | System dashboard, appoint and remove committee members, change the chair, settings, audit log                                   |
| Errors               | 403 not allowed, 404 not found, election closed message                                                                         |

# 11. Security design

| **Threat**                   | **Control**                                                                                              |
|------------------------------|----------------------------------------------------------------------------------------------------------|
| Impersonation                | Voter list match, email code, password                                                                   |
| Double voting                | Transaction plus unique constraint                                                                       |
| Loss of secrecy              | No user id on ballots, coarse timestamps                                                                 |
| Stolen passwords             | Hashing, login attempt limit, strength rules                                                             |
| Interception                 | HTTPS everywhere on the live system                                                                      |
| SQL injection                | Django ORM and parameterised queries                                                                     |
| Cross-site scripting         | Template auto-escaping, validate all input                                                               |
| Cross-site request forgery   | Django CSRF tokens on every form                                                                         |
| Insider tampering            | Audit logs, no ballot editing, role checks                                                               |
| Abuse of power by one person | Separation of duties, chair-only poll control, conflict rules for committee members, every action logged |
| Secrets exposed              | Keys and passwords in environment variables, never in GitHub                                             |
| Data loss                    | Database backup before polls open and after they close                                                   |
| Disputed or rigged count     | Candidates’ agents watch, check the ballot count and sign or dispute the result                          |

# 12. Testing strategy

| **Type**          | **What**                                                                           | **Who**                        |
|-------------------|------------------------------------------------------------------------------------|--------------------------------|
| Unit tests        | Rules such as one vote and OTP expiry                                              | Backend, Database              |
| Integration tests | Whole flows: sign-up to vote to result                                             | Testers                        |
| Permission tests  | Every role tries the pages of every other role (the table in 2.4 is the checklist) | Testers, Backend               |
| Manual test cases | Spreadsheet of cases for every module                                              | Testers                        |
| Security tests    | Wrong passwords, repeated votes, direct URL access, bad input                      | Testers, Database and Security |
| Usability test    | Two or three non-team students try voting on phones                                | Product Owners, Testers        |
| Mock election     | Full run with test voters, then compare the tally with a manual count              | Everyone                       |

Use made-up test data only. Never use real student records.
