# FoCVote user guide

Live site: https://focvote-fud.vercel.app

## Voter

**Sign up (once)**
1. Tap **Sign up**, enter your registration number and personal email, then **Send my code**.
2. Open your email (check spam), enter the 6-digit code and tap **Check code**. It lasts 10 minutes.
3. Set a password of 8 characters or more and tap **Save password**.

**Vote**
1. Log in with your registration number and password.
2. Under **Elections**, tap **Vote now**.
3. Choose one candidate for each position, or leave **Abstain**. Tap **Review my choices**.
4. Check, then tap **Confirm my vote**. It cannot be changed.
5. Note the receipt code if you want it. It is shown once. Keep it private.

A countdown shows when polls open and close. Results appear after the chair publishes them.

**Problems**

| You see | Do this |
|---|---|
| No code arrives | Check spam and the email you typed. Wait 60 seconds, then **Send a new code**. |
| Sign-up gives no code | Your number may be missing from the voter list or already registered. Ask the committee. |
| Forgot password | **Log in**, then **Forgot password?** |
| Login is blocked | After 5 wrong passwords, wait 10 minutes. |
| You were logged out | 30 minutes without activity. Log in again. |

## Candidate's agent

The committee assigns your registration number to one candidate. You keep your own account and vote. Open **Agent desk** to:
- see the countdown, turnout, and whether ballots in the box match voters marked
- send a concern to the committee and read the reply
- after polls close, see the count and **Accept** or **Dispute** it, once

## Committee member

Log in as usual. **Elections** is your own voting. **Committee** is your work.

| Task | Where |
|---|---|
| Load voters | **Voter list**, upload a CSV with the columns `reg_no,full_name,level`, **Preview**, then import |
| Disable or enable a voter account | **Accounts** |
| Create an election | **Elections**, **Add election**, then add positions and at least two candidates each |
| Assign agents | **Agents**, choose the election, type the registration number beside the candidate |
| Answer a report | **Agents**, choose the election |
| Watch turnout | **Turnout** |

Fill in each candidate's registration number. It is how the system stops a candidate being an agent or a committee member. You cannot open, close or publish.

## Committee chair

Everything a member does, and on the election page:
1. **Open polls**. The election is then locked. Voting works only between its start and end times.
2. **Close polls** when time is up. They cannot be reopened.
3. Read the agents' reports and signatures, tap **See the count**, then **Publish results**.

The chair also reads the **Audit** log.

## System administrator

Log in with your username. **System** shows counts, recent activity and warnings. Under **Appointments**: **Appoint a member** (the student must have signed up), **Set as chair**, or **Remove**. You cannot vote or open election pages. Back up the database on the server before polls open and after they close.
