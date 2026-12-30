# Mock election with students

Use made-up registration numbers only. `mock-voters.csv` has 40 (`MOCK/CSC/001` to `040`). Testers use their own email, so tell them it will be stored until the test data is removed.

## Before the day

- [ ] Back up: `sudo mysqldump --single-transaction --no-tablespaces focvote > ~/before-mock.sql`
- [ ] Sign up one test number with a real email and confirm the code arrives
- [ ] Appoint two members and a chair from signed-up testers; remove `ADMIN001`
- [ ] Chair closes and publishes the old sample election if it is still open
- [ ] Disable demo accounts you do not need (**Committee, Accounts**). They share one password
- [ ] Upload `mock-voters.csv` and give each tester one number
- [ ] Create the mock election, with 2 positions and 2 or 3 candidates each, and candidate registration numbers. Set the start time later than now, so voters see the countdown
- [ ] Assign two agents
- [ ] Ask testers to sign up a day early. Email providers limit how many messages an account sends in a day

The turnout percentage counts everyone on the voter list, including demo entries still on it.

## Roles

| Person | Number of people |
|---|---|
| Chair | 1 |
| Committee members | 2 |
| Agents (they also vote) | 2 |
| Voters | 15 to 30 |
| Note taker | 1 |

## Script

| No. | Who | Do | Expect | Pass? |
|---|---|---|---|---|
| 1 | Voter | Sign up with an assigned number | Code arrives, password saved | |
| 2 | Voter | Sign up with a number not on the list | No code | |
| 3 | Voter | Try to vote before opening | Countdown, no vote button | |
| 4 | Member | Look for open, close, publish | No buttons | |
| 5 | Chair | Open polls | Election locked | |
| 6 | Member | Try to edit a candidate | Not possible | |
| 7 | Voters | Vote, then write the same choices on paper and put it in a box, no name | "Your vote has been recorded" | |
| 8 | Voter | Try to vote again | Refused | |
| 9 | Voter | Open `/committee/` and `/system/` | 403 | |
| 10 | Agent | Check the agent desk, send a concern | Box matches voters marked; committee sees it | |
| 11 | Member | Reply to the concern | Agent sees the reply | |
| 12 | Chair | Close polls | Voting stops | |
| 13 | Agents | Compare the count, accept or dispute | Signature recorded once | |
| 14 | Chair | Publish | Voters see results | |
| 15 | Note taker | Count the paper slips | Same as the system's count | |

## Feedback to collect from each tester

Phone and browser; how many minutes from opening the site to voting; anything confusing; anything that looked broken (screenshot).

## Afterwards

- [ ] Save the CSV export, the audit log screenshots and the feedback for the report
- [ ] Fix what failed, then repeat those rows
- [ ] To remove the test data: `sudo mysql focvote < ~/before-mock.sql` (this undoes everything since the backup)
