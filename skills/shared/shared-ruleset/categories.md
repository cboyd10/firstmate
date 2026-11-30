<!-- Audience: human + agent. The review categories and lenses every review uses, in the rule format, from the team PR expectations. Not rules. -->
# Review categories

These come from the team PR expectations. They are not rules: they name the
kind of problem a judgment finding is. Reviews cite them by ID.

- A **blocking category** blocks a PR only with concrete evidence: a failing
  input or scenario, a query in a loop with rough counts, or the caller that
  breaks. Without evidence, the finding is a question.
- A **non-blocking category** is always non-blocking.
- A **review lens** is something to look for while reading. A finding found
  through a lens cites the category it falls in; it cites the lens only when
  no category fits, and is then non-blocking.

### core-functionality · Core functionality

blocking category · from: team PR expectations

The code doesn't do what the PR description or the acceptance criteria say it should.

### security · Security issue

blocking category · from: team PR expectations

Introduces a vulnerability that exposes personal or sensitive data or compromises the system.

### code-standards · Code standards violation

blocking category · from: team PR expectations

Deviates majorly from established project or style conventions.

### code-smell · Code smell

blocking category · from: team PR expectations

Poor structure, poor readability, or an antipattern.

### regression · Regression

blocking category · from: team PR expectations

An unintended side effect, or a change that breaks existing functionality.

### performance · Performance

blocking category · from: team PR expectations

Negatively impacts performance or resource usage, such as network requests, database calls, large in-memory lists, or loops.

### failing-tests · Failing tests

blocking category · from: team PR expectations

The change clearly breaks existing tests. Reviewers don't run the suites (CI owns that) but call out changes that obviously break them.

### missing-tests · Missing tests

blocking category · from: team PR expectations

A change with testable behavior and no test. Rare exceptions: client styling or configuration.

### documentation · Documentation

blocking category · from: team PR expectations

A change that requires a documentation update that hasn't been made.

### style-preference · Style preference

non-blocking category · from: team PR expectations

Style that differs from your own; minor spacing or indentation.

### doc-nitpick · Documentation nitpick

non-blocking category · from: team PR expectations

Minor inconsistencies, typos, and other issues with no impact.

### optional-feature · Missing optional feature

non-blocking category · from: team PR expectations

Core functionality is met, but an optional feature mentioned in passing is absent.

### minor-refactor · Minor refactor opportunity

non-blocking category · from: team PR expectations

An improvement that doesn't change behavior and can be a separate PR.

### unrelated-improvement · Unrelated improvement

non-blocking category · from: team PR expectations

A suggestion unrelated to this PR, for a separate PR.

### complexity · Complexity

review lens · from: team PR expectations

Can you understand the code, and will a different developer (or the author, later) still follow it? Flag "workaround" or "temporary" code that needs a permanent fix.

### consistency · Consistency

review lens · from: team PR expectations

Does it follow working, established patterns already in the project? Is there existing code or a library it could reuse?

### conventions · Conventions

review lens · from: team PR expectations

Industry-wide and library, framework, and language conventions are followed.

### error-handling · Error handling

review lens · from: team PR expectations

Is error handling consistent across the codebase, and are edge cases handled? A gap that's out of scope should at least be referenced by a TODO.

### naming · Naming

review lens · from: team PR expectations

Longer, more specific names are preferred (ALL-6). Raise a naming concern as a comment that starts a discussion about how to rename.

### scalability · Scalability

review lens · from: team PR expectations

Can it be refactored or rewritten without much impact, and can it handle future scenarios that are slightly different?
