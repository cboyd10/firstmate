<!-- Audience: human (edits) + script (reads the json block). The team board's settings. -->
# team-board parameters

`scripts/team_board` reads the first `json` block below on every run.
Edit the block; the prose is for people.

- **limits:** working hours each status gets before its issue moves to
  Needs attention. Weekdays only; 24 is one working day.
- **extra_jql:** a clause added inside the project scope, e.g.
  `AND project != LTA` or `OR project = LBSN`. Empty for none.
- **worked_types:** the issue types the board shows, as Jira names them
  (case doesn't matter). Acceptance Criteria and Inquiry sub-tasks are
  never shown, whatever this list says.

```json
{
  "limits": {
    "In Progress": 24,
    "In Review": 24,
    "Ready For Testing": 24,
    "In Testing": 24
  },
  "extra_jql": "",
  "worked_types": ["Story", "Technical Story", "Improvement", "Bug", "Technical task", "Defect"]
}
```
