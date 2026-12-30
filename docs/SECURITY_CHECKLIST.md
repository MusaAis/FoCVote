# Security checklist

| Control | Where |
|---|---|
| Salted password hashes; codes hashed | config/settings.py, accounts/services.py |
| CSRF tokens, auto-escaping, form validation, ORM only | templates/, */forms.py |
| Secrets only in .env | config/settings.py, .env.example |
| DEBUG off by default, ALLOWED_HOSTS, secure HTTP-only cookies, HTTPS redirect, HSTS | config/settings.py |
| Rate limits on login (per account and address), codes, sign-up and reset | accounts/services.py, accounts/views.py |
| Same message whether or not an account exists | accounts/views.py |
| Only Vercel can reach the app (after ORIGIN_SECRET is set) | accounts/middleware.py, deploy/lock_vercel.sh |
| Pages are never cached | accounts/middleware.py |
| Role checks on every protected page | committee/permissions.py, docs/PERMISSIONS.md, committee/tests.py |
| Separation of duties: the system administrator cannot reach election pages, the committee cannot reach system pages | committee/permissions.py |
| Only the chair opens, closes and publishes; refused attempts are logged | elections/views.py, results/views.py |
| One active chair, enforced by the database | committee/models.py |
| Candidates and agents cannot join the committee, and members cannot become either | committee/services.py, elections/forms.py, agents/services.py |
| Appointments, removals, chair changes and system administrator logins are logged; removal is soft | committee/views.py, results/signals.py |
| No page edits ballots; audit log cannot be changed through the app | voting/, results/models.py |

## Limits to know
- Anyone with database or server access can change data. Restrict who has it, and compare the tally with turnout.
- A committee member can add voters during an election. It is logged, and the chair should review the audit log.
- The candidate conflict check matches registration numbers, so fill them in for every candidate.
- The system administrator appoints the committee and also runs the server, so keep that account to one or two trusted people.
- Sending a code takes longer for a real account than an unknown one.
- Five wrong passwords lock an account for 10 minutes, so someone can lock out another student on purpose.

## Before a real election
- [ ] Fresh database without demo accounts; create the system administrator with `python manage.py createsysadmin`, then appoint the committee
- [ ] ORIGIN_SECRET set in Vercel and in .env
- [ ] Real SMTP settings; a sign-up code arrives on a phone
- [ ] Mock election on real phones, counted by hand
- [ ] Database backup taken and a restore tried
