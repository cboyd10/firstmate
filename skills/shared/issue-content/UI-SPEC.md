<!-- Audience: agent. How a ticket that adds a screen or changes a layout specifies it. Read at WRITE step 5. -->
# UI spec

When the ticket adds a screen or changes a layout, build the
mockup before writing Required behavior.

## Mockup

- `<name>-mockup.html`: the app's real CSS ported into one page, new
  elements outlined in a bright color, numbered callouts, one frame per
  state (default, empty, loading, error, each dialog state, each role that
  sees it differently), each a `<section data-frame="{state name}">`.
- Each frame carries a brief key inside the mockup: what the frame shows
  and what each numbered callout or outlined element is, in a few words.
  The PNG shows it too, so someone looking at the attachment alone
  doesn't have to dig through the description.
- Run `~/.agents/skills/issue-content/scripts/mockup_render <name>-mockup.html`. It renders
  `<name>-mockup.png` at full page height and lists every CSS custom
  property used but not defined (a missing one silently drops the whole
  rule) and every external or missing reference. Fix what it lists, then
  look at the PNG. Render only after writing or editing the HTML: a
  revision that leaves the HTML unchanged keeps the PNG it has. For a fit
  claim at another width, add `--width N`: it writes
  `<name>-mockup-N.png` and leaves the 1280 PNG alone.
- Required behavior's numbered parts match the callouts, with the exact
  on-screen text. When the text and the mockup disagree, the text wins:
  fix the mockup.
- Text-only changes give the old and new text instead of a mockup.
- When several tickets touch the same page, keep their shared files,
  shared components, and element order consistent.

## Text-only spec

When the connector's format says the mockup isn't released with the
ticket, the mockup is still built, as the planner's aid at SIGN OFF, but
the text is the whole spec: nothing depends on the mockup, and the cold
reader never sees it.

- Required behavior holds one subsection per frame, named for its state.
- Each numbered part names the element, the component or design token it
  uses (from the pattern to copy), its position relative to elements
  already named, and its exact on-screen text.
- Every UI criterion points at the part it checks, by frame and number.

## Judgment checks

In the one numbering CONTENT.md describes.

| # | Check |
|---|---|
| J11 | Required behavior text and the mockup agree |
