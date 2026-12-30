# Modules

## committee/
Committee appointments, the chair, conflicts of interest, permission decorators, the system pages and `createsysadmin`.

Questions you may be asked:
1. **Why is a committee member not a separate role on the user?** They stay voters; an active `CommitteeMember` row adds the powers, and `removed_at` takes them away without losing history.
2. **How is there only one chair, even if two requests arrive together?** `set_chair` locks the rows and demotes before promoting; the unique `chair_slot` column makes the database refuse a second chair.
3. **Why not a conditional unique constraint?** MySQL does not support it, so the column is 1 for the chair and empty for everyone else.
4. **Why can the system administrator not open election pages?** Separation of duties: nobody both runs the server and runs the election through the application.
5. **What stops a candidate joining the committee?** `conflict_of` checks candidates and agents in unpublished elections; the candidate form and agent rule check the other direction.

The other modules are described in Phase 8.
