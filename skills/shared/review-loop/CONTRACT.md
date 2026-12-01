<!-- Audience: agent + human. What a review connector supplies to the review loop: its slots, its connector.json, the PR BUNDLE and THREAD shapes its commands print, its facts module, and the invariants it never bends. A test checks every review connector.json against this file. -->
# The review connector contract

A review connector is an ordinary skill the user invokes with a PR URL, a
`comments` keyword and URL, or nothing (a batch). Its SKILL.md says to
follow `LOOP.md` and adds only what its slots name; its `connector.json`
fills the slots below. The loop never names a connector, and a connector
never adds, skips, or reorders a step.

## Slots

| Slot | Need | Supplies | Read by |
|---|---|---|---|
| `url` | required | the PR URL pattern with named groups, an example, and the folder name built from the groups | review_intake, review_dismiss |
| `root` | required | the archive folder under `$FIRSTMATE_HOME`, one per connector, with its own index.html and last-run.json | every script |
| `setup` | required | the file that says which tokens or sign-in the scripts need and what to tell the user when one is missing | LOOP.md's rules |
| `inbox` | required | the command listing open PRs as reviewer and as author, one inbox item each | review_intake batch |
| `fetch` | required | the command printing one PR's bundle parts: `runner`, `pr`, and `issue` | review_intake |
| `gone` | required | the command recording why a folder's PR left the inbox | review_intake batch |
| `skip` | required | the skip rules: drafts, bot authors (with an optional bots file), and what a PR with no linked issue does | review_intake batch |
| `scope` | required | the scope file, and the scope module and rulesets review-checks is handed (ADR 0018) | the brief, render_guide, review_finish, REVIEWING.md |
| `facts` | required | the facts module: the guide's chips, issue line, and sub-task labels; the index's groups, chips, and rule table | render_guide, render_index |
| `hygiene` | required | the file of the hygiene checks, pass or fail, never findings | the brief, REVIEWING.md step 4 |
| `wording` | required | the tracker's words: its name, the URL templates, the issue key pattern, the posting hints, the index title | render_guide, render_index, review_intake |

## connector.json

One file in the connector's folder. `scripts/review_connector.py` loads
and checks it; nothing else parses it. A fictional example:

```json
{
  "contract": 1,
  "loop": "review-loop",
  "name": "review-example-pr",
  "tracker": "Example Tracker",
  "slots": {
    "url":     {"value": {"pattern": "(?P<host>https?://[^/]+)/(?P<repo>[^/]+)/pulls/(?P<id>\\d+)",
                          "example": "https://example.test/recipes/pulls/12",
                          "folder": "{repo}-{id}"}},
    "root":    {"value": "example-pr-reviews"},
    "setup":   {"file": "README.md#Setup"},
    "inbox":   {"run": "example_open_prs"},
    "fetch":   {"run": "example_pr_fetch {url}"},
    "gone":    {"run": "example_pr_fetch --gone {url}"},
    "skip":    {"value": {"draft": true, "bots": "bot-authors.txt", "no_issue": "fetch"}},
    "scope":   {"file": "~/.agents/skills/example-formats/REVIEW-SCOPE.md",
                "value": {"module": "~/.agents/skills/example-formats/scripts/example_review_scope.py",
                          "rulesets": ["shared-ruleset"]}},
    "facts":   {"value": {"module": "scripts/example_review_facts.py"}},
    "hygiene": {"file": "SKILL.md#Hygiene"},
    "wording": {"value": {"tracker": "Example Tracker",
                          "file_url": "{pr_url}/files#{file}",
                          "issue_url": "{EXAMPLE_BASE_URL}/issues/{key}",
                          "issue_key": "#\\d+",
                          "issue_class": "issue",
                          "diff_tab": "in the Files tab",
                          "pr_comment": "the conversation's comment box",
                          "open_in": "Open in Example Tracker",
                          "truncated": "truncated by Example Tracker",
                          "index_title": "Example PR reviews"}}
  }
}
```

Rules:
- `"loop": "review-loop"` marks a review connector; the planning and
  pickup loops skip the file. `name` is the connector's folder name;
  `tracker` names the tracker.
- Every slot in the table appears, and each has `file`, `run`, or
  `value`; every slot is required, so none is waived.
- `file` is relative to the connector's folder, or
  `~/.agents/skills/<skill>/FILE`; a `#Heading` suffix names a heading that
  exists in that file. `run` is a script in the connector's `scripts/` or
  such a path. `{url}`, `{folder}`, and `{role}` are the only placeholders.
- `url.value.pattern` compiles, `example` matches it, and `folder` names
  only the pattern's named groups.
- `root.value` is one folder name. Two connectors never share one: a
  folder written before review-loop names no connector, and its parent
  folder's name says which connector made it.
- `inbox`, `fetch`, and `gone` have `run`; `fetch` and `gone` take
  `{url}`. Each prints JSON to stdout and exits 0, or exits non-zero with
  its message on stderr.
- `skip.value`: `draft` is true or false; `bots`, when given, is a file in
  the connector's folder, one username per line, `#` comments allowed;
  `no_issue` is `skip` (a batch skips the PR and lists it under the
  skipped reasons) or `fetch` (a batch fetches it for the index but
  doesn't review it).
- `scope` has `file` and `value` (`module`, a `.py` file; `rulesets`, at
  least one ruleset skill), as pickup-loop's slot.
- `facts.value.module` is a `.py` file that imports and has every name in
  The facts module below.
- `wording.value` has every key in The wording below; `issue_key`
  compiles; a URL template uses only its placeholders in The wording and
  at most one environment variable.

## The inbox item

`inbox` prints `{"runner": "<the signed-in username>", "prs": [ITEM]}`,
reviewer items first. An ITEM:

    {"url", "role": "reviewer|author", "repo", "repo_path", "id", "title",
     "issue_keys": [...], "author": {"name", "display"}, "draft",
     "branches": {"from", "to"}, "head_commit", "updated", "comment_count",
     "reviewers": [{"name", "display", "status"}],
     "tracker": {"listing": {...}, ...}}

An item may add `"bot": true` when the tracker marks its author as an app
or bot; a batch skips it as the bots file's authors are skipped. A PR in
both roles is listed once per role; the loop keeps the first.
`updated` and `comment_count` route the PR (a change in either is the
comments route), so they must change when a comment is added, edited, or
deleted. `tracker.listing` is copied into run.json's `listing` for the
facts module's index rules; the rest of `tracker` overlays the fetched
`pr.tracker`, since an inbox listing can carry counts the single-PR call
lacks.

## The PR bundle

`fetch` prints `{"runner", "pr", "issue"}`. review_intake adds
`connector`, `fetched_at`, and `since`, marks generated files, sets
`clone`, and writes the PR BUNDLE as the folder's `bundle.json`:

    {"connector": "<connector name>", "fetched_at": "YYYY-MM-DDTHH:MM",
     "runner": "<username>", "since": SINCE or null, "issue": ISSUE,
     "pr": {"id", "url", "title", "description", "repo", "repo_path",
            "author": {"name", "display"}, "draft", "branches": {"from", "to"},
            "head_commit", "updated", "comment_count", "issue_keys": [...],
            "reviewers": [{"name", "display", "status"}],
            "files": [FILE], "threads": [THREAD], "diff_truncated",
            "clone": "<path>" or null, "tracker": {...}}}

- `repo_path` is how the tracker names the repository (`project/repo`,
  `owner/repo`); its last two parts match a local clone's origin URL, and
  it names the folder's state key.
- `issue_keys` are the linked issues' keys, empty when the PR links none.
- `issue` is opaque to the loop: whatever the connector's scope and facts
  modules read (a list; empty without a linked issue). The loop only
  passes it on.
- `tracker` holds facts only the facts module reads (build or check
  status, merge state, approvals, open tasks).
- A FILE: `{"path", "old_path", "change", "binary", "truncated",
  "generated", "hunks": [{"old_start", "old_span", "new_start",
  "new_span", "truncated", "lines": [{"type": "ADDED|REMOVED|CONTEXT",
  "old", "new", "text"}]}]}`, in the tracker's order. `change` is the
  tracker's word (`ADD`, `MODIFY`, `DELETE`, `MOVE`).
- SINCE, on a re-review with new commits: `{"from_commit", "files":
  {"<path>": [new line numbers]}, "fallback": null or "no clone" |
  "force-push" | "target merged in"}`.

### THREAD

Every comment thread on the PR, open or resolved, oldest first, in one
shape for every tracker:

    {"id": "<string>", "state": "open|resolved", "kind": "inline|general",
     "file": "<path>" or null, "line": 12 or null, "side": "old|new",
     "orphaned": false, "task": false,
     "messages": [MESSAGE]}

    MESSAGE: {"id": "<string>", "author": {"name", "display"},
              "at": "YYYY-MM-DDTHH:MM", "text": "<markdown>",
              "replies": [MESSAGE]}

- Ids are strings, unique within the PR across threads and messages; they
  are what threads.json cites and what state.json's seen ids hold.
- `kind` is `inline` when the thread is anchored to a file (`file` set),
  else `general`. `side` is `old` when the anchor is on the removed side
  of the diff. `orphaned` is true when the anchored line has changed
  since.
- `task` is true when the tracker marks the thread as something the
  author must do before merging.
- A thread's messages nest the way the tracker shows them; a tracker with
  flat threads lists the first message with the rest as its replies.

## The facts module

A `.py` module, imported by path. It reads only what the loop hands it;
no network, no files.

| Name | Is | Used for |
|---|---|---|
| `chips(bundle)` | `[(tone, text)]`, tone one of `met`, `block`, `nonblock`, `other` | the guide header's fact pills |
| `issue_header(bundle, issue_url)` | HTML, or `""` without a linked issue; `issue_url(key)` gives an issue's link | the guide header's issue line |
| `subtask_label(bundle, key)` | the summary of the sub-task a criterion names, or None | Coverage rows |
| `index_issue(pr)` | the index row's issue words, or `""` | index rows |
| `index_group(pr)` | one of `GROUPS`' ids, or `unchanged` | index grouping |
| `index_chips(pr)` | `[(class, text)]` in reading order | index rows |
| `GROUPS` | `[{"id", "cls", "title", "color", "count", "hint"}]`, in page order; `"after_mine": true` puts "Your PRs" before that group | index sections and the count line |
| `RULE_ROWS` | `[(group title, rule)]` | the index's rule table |
| `SKIP_REASONS` | `[(reason, title, hint)]` for the skip reasons review_intake records (`draft`, `bot`, `no-key`) | the index's skipped section |
| `GONE` | `{"words": {gone state: label}, "hint"}` | the index's left-the-inbox section |

The index's `pr` is one row: `pr.pr` (the bundle's pr), `pr.bundle`,
`pr.role`, `pr.run` (run.json), `pr.changes` and `pr.listing` (run.json's
parts), `pr.blocking` (blocking findings not dismissed), `pr.reviewed()`
(a finished review of the head commit), and the loop's own chips, which
`index_chips` places: `pr.change_chips()`, `pr.review_chips()`,
`pr.size_chips()`.

## The wording

`wording.value`, every key a string. Phrases are trusted text inserted as
written.

| Key | Is |
|---|---|
| `tracker` | the tracker's name in running text |
| `file_url` | a changed file's link: `{pr_url}`, `{file}`, `{file_sha256}` |
| `issue_url` | an issue's link: `{key}`, and any named group of `issue_key` (`{repo}`, `{number}` for a key like `owner/repo#12`) |
| `issue_key` | a regular expression matching an issue key in review text, linked to `issue_url` |
| `issue_class` | the CSS class on issue links |
| `diff_tab` | where an inline comment is posted ("in the Files tab") |
| `pr_comment` | where a general comment is posted |
| `open_in` | the PR link's words |
| `truncated` | why a diff stops short ("truncated by Example Tracker") |
| `index_title` | the index page's title |

A URL template may name one environment variable in braces
(`{EXAMPLE_BASE_URL}`); render_guide fills it and stops with a message
naming the variable and the `setup` file when it isn't set.

## Invariants

No connector bends these:
- read-only on the tracker: nothing posts, replies, resolves, approves,
  or edits code; the only local change outside the archive is `git fetch`
  in a matching clone;
- scripts own the files: the model writes only review.json and
  threads.json; every other file in a PR folder is a script's;
- the same guide from every connector: the same sections, review.json
  and threads.json formats, dismiss, and re-review;
- routing: a new head commit is a full review, new or changed comments
  alone are the comments route, nothing changed is a skip;
- every finding cites a rule, and every thread verdict cites what it
  read.
