<!-- Audience: agent + human. Terms the personal skills share. -->
# Glossary: personal skills

The vocabulary of the user's personal planning skills: GitHub issues for
personal repos, and reviews of GitHub pull requests. Effort, ticket, planning loop, cold read, and breakdown
terms are shared: `skills/shared/GLOSSARY.md`.

## Terms

### Personal planning: autonomy

**AFK**:
The default autonomy of a GitHub **TICKET**: a pickup session completes it
unattended. Every code change pickup can make is AFK, and its Autonomy
section says `afk` with no justification.

**HITL**:
A GitHub **TICKET** a pickup session literally cannot do, stated in one
line: **Cannot:** {the exact action, naming the system} and **Because:**
{the exact reason}. It lists the files its steps have the user change, and
the code that depends on it is its own **AFK** ticket, blocked by it.
Pickup gives it an assisted run: it helps but never does the step. Never a downgrade at pickup: a ticket that
would need one was written or split wrong.
_Avoid_: blocked, manual

### Personal reviews

**LINKED ISSUE**:
The GitHub issue a pull request is held to in a review: the one its
closing reference names (`Closes #41`), else the one its `issue-N` branch
names. Its key is `owner/repo#N`. A PR with neither gets a review without
Purpose or Coverage, and a batch lists it without reviewing it.
_Avoid_: related issue, mentioned issue

### Personal skill retros

**RETRO FINDING**:
A friction point a skill retro found in a skill's recent sessions or the
lead's intake, with its category, signal, cited evidence, sessions
affected, cost, and suggested fix. The lead keeps, declines, or merges
each; a kept one becomes a requirement of the planning effort the retro
hands off.
_Avoid_: issue, problem, suggestion

**LEAD ONLY**:
A **RETRO FINDING** that rests on the lead's intake alone: no session
shows it. It is ranked and given a verdict like any other.
