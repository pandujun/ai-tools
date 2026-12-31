# Triage Labels

The skills speak in terms of five canonical triage roles. This file maps those roles to the actual label strings used in this repo's issue tracker.

| Canonical role             | Label in our tracker | Meaning                                  |
| -------------------------- | -------------------- | ---------------------------------------- |
| `needs-triage`             | `needs-triage`       | Maintainer needs to evaluate this issue  |
| `needs-info`               | `needs-info`         | Waiting on reporter for more information |
| `ready-for-agent`          | `ready-for-agent`    | Fully specified, ready for an AFK agent  |
| `ready-for-human`          | `ready-for-human`    | Requires human implementation            |
| `wontfix`                  | `wontfix`            | Will not be actioned                     |

When a skill mentions a role (e.g. "apply the AFK-ready triage label"), use the corresponding label string from this table. A `Detected existing labels/statuses: ... (detected from ...)` note under the table, when present, records labels or statuses already used by this repo's tracker — verify or correct it.

Edit the "Label in our tracker" column to match whatever vocabulary you actually use. If the project's tracker already uses other labels or statuses (Jira statuses, Codeup/enterprise-tracker custom fields, ...), map each role to those existing values instead of creating duplicates; leave a role as `TBD` when its mapping is not yet decided. If the tracker cannot represent labels, say so in `docs/agents/issue-tracker.md` and describe how each role is recorded instead.
