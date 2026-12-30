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
| Role checks on every admin and agent page | accounts/decorators.py, agents/views.py, results/views.py, agents/tests.py |
| No page edits ballots; audit log cannot be changed through the app | voting/, results/models.py |

## Limits to know
- Anyone with database or server access can change data. Restrict who has it, and compare the tally with turnout.
- The admin can add voters during an election. It is logged, but the committee should review the audit log.
- Sending a code takes longer for a real account than an unknown one.
- Five wrong passwords lock an account for 10 minutes, so someone can lock out another student on purpose.

## Before a real election
- [ ] Fresh database without demo accounts; create the admin with `python manage.py createsuperuser`
- [ ] ORIGIN_SECRET set in Vercel and in .env
- [ ] Real SMTP settings; a sign-up code arrives on a phone
- [ ] Mock election on real phones, counted by hand
- [ ] Database backup taken and a restore tried
