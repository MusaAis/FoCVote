# Permissions

| Action | Sys admin | Chair | Member | Agent | Voter |
|---|---|---|---|---|---|
| System dashboard, server and system information | Yes | - | - | - | - |
| Appoint or remove members; set or change the chair | Yes | - | - | - | - |
| Voter list; disable or enable voter accounts | - | Yes | Yes | - | - |
| Elections, positions, candidates (draft only) | - | Yes | Yes | - | - |
| Accredit or remove agents; answer reports | - | Yes | Yes | - | - |
| Open polls, close polls, publish results | - | Yes | - | - | - |
| Live turnout and ballots in the box | - | Yes | Yes | Own election | - |
| Export results | - | Yes | Yes | - | - |
| Report a concern; sign off the count | - | - | - | Yes | - |
| See published results | - | Yes | Yes | Yes | Yes |
| Vote | - | Yes | Yes | Yes | Yes |
| Read the audit log | Yes | Yes | - | - | - |
| Edit or delete a ballot or vote status | No one | No one | No one | No one | No one |

A refused page returns 403. A visitor who is not logged in is sent to login.

## Views and their guard

| Guard (committee/permissions.py) | Views |
|---|---|
| `sysadmin_required` | committee: system, members, history, appoint, appoint_confirm, remove, chair; results: system_audit |
| `committee_required` | committee: dashboard; accounts: voters, upload, voter_edit, voter_delete, users, toggle_user; elections: election_list, detail, edit, delete; agents: manage_list, manage, assign, remove, reply; results: turnout, export |
| `chair_required` | elections: poll (open, close); results: publish, audit |
| Login, then a rule in the view | voting: dashboard, ballot (voter accounts only); results: results; agents: desk, report, sign (accredited agents only) |
| Login | accounts: profile, change_email, confirm_email |
| Public | home, signup, verify, resend, set_password, forgot, login, logout |

The system administrator can open their own profile, to manage their password.
