<!-- Audience: team. DRAFT or READY; deleted on release. -->
# Archive a recipe from the recipe list

**Repo:** lead/recipes

Cooks archive recipes they no longer make, so the recipe list shows only the ones they still cook. Archiving keeps the recipe and its history, and it can be found again under the archived filter.

## Blocked by

- #12: the recipe list's filter bar

## Autonomy

afk

## Current behavior

The recipe list shows every recipe. A recipe can only be deleted, which removes its shopping-list history too.

## Required behavior

### Recipe list, recipe row

1. Each row's actions menu has an "Archive" item below "Edit".
2. Choosing "Archive" removes the row from the list and shows the toast "Recipe archived" with an "Undo" button for 5 seconds.

### Recipe list, archived filter

1. The filter bar has an "Archived" option after "All".
2. With "Archived" chosen, the list shows only archived recipes, each row's actions menu offering "Restore" instead of "Archive".

- Archiving a recipe archives its shopping items too.
- Existing recipe deletion still works.
- Not included: archiving several recipes at once.

## Technical requirements

1. `GET /recipes` takes `archived=true` to list archived recipes; the mobile client reads this parameter.

## Acceptance criteria

1. Should remove an archived recipe from the default list and show the toast "Recipe archived".
2. Should list only archived recipes when the "Archived" filter is chosen.
3. Should restore a recipe to the default list when "Restore" is chosen.
4. Should still delete a recipe and its shopping items when "Delete" is chosen.

## Test criteria

1. Should keep a recipe's shopping items, marked archived, after it is archived.

## Read first

| Path#symbol | Why |
|---|---|
| `src/recipes/service.py#archive_shopping_items` | Pattern to copy: the soft delete and its audit row |
| `src/recipes/routes.py#list_recipes` | The list endpoint the archived filter changes |
| `web/src/RecipeList.tsx#RecipeList` | The list page whose rows and filter bar change |

## Files to change

| Path | Change | Kind | Layer | Why |
|---|---|---|---|---|
| `migrations/0007_archived_at.sql` | add | prod | data | Adds the archived_at column |
| `src/recipes/service.py` | edit | prod | back end | `archive()` and `restore()` set archived_at and archive the recipe's shopping items |
| `src/recipes/routes.py` | edit | prod | back end | `archived=true` on the list endpoint, and the archive and restore routes |
| `web/src/RecipeList.tsx` | edit | prod | front end | The Archive and Restore items, the toast, and the Archived filter |
| `tests/test_archive.py` | add | test | back end | Service and route tests |
| `web/src/RecipeList.test.tsx` | add | test | front end | Page tests for the menu, toast, and filter |

## Test seams

| Test seam | Criteria | Catches | Misses |
|---|---|---|---|
| `RecipeService.archive()` | AC-3, AC-4, TC-1 | the column, the shopping items, restore, delete | the HTTP status and the page |
| `GET /recipes` | TR-1, AC-2 | the archived parameter and the filtered rows | the page's filter control |
| `RecipeList` | AC-1 | the menu item, the row leaving, the toast text | the database |

## No-TDD

None.

## Steps

1. Add `migrations/0007_archived_at.sql`; `alembic upgrade head` exits 0.
2. Add `archive()` and `restore()` to the service; `tests/test_archive.py::test_archives_items` passes.
3. Add `archived=true` and the routes; `tests/test_archive.py::test_lists_archived` passes.
4. Add the menu items, toast, and filter to the page; `web/src/RecipeList.test.tsx` passes.

## Verify

| Name | Command | Timeout min |
|---|---|---|
| tests | `pytest -q` | 15 |
| web tests | `npm --prefix web test -- --run` | 10 |
| lint | `ruff check .` | 5 |

## Out of scope

- Renaming the service's `delete()`: a cleanup with no behavior change; not planned.

## Planned against

a1b2c3d

## Attachments

- archive-mockup.html: the recipe row's menu and the archived filter
- archive-mockup.png: the same, rendered

## Review

Breakdown: One issue: one behavior, r3 c4/3 t3 s4, no reuse found (rules 2, 5).
Cold read: pass, 0 questions, 0 assumptions, sonnet-5.5

### Unbacked choices
- No precedent: chose a 5-second toast over a 10-second one because the list's other toasts last 5 seconds.

### Backed details
- Layers: data, back end, front end, infra (the repo names none)

### Judgment evidence
- J1: "Cooks archive recipes they no longer make"
- J2: n/a: one blocker, named in Blocked by
- J3: "Existing recipe deletion still works."
- J4: "Should still delete a recipe and its shopping items"
- J5: n/a: the one technical requirement names its dependent, the mobile client
- J7: "Not included: archiving several recipes at once."
- J8: n/a: no shared code changes
- J11: n/a: the design is text only (github-formats)
- J12: n/a: every behavior was grilled
- J14: "Should remove an archived recipe from the default list and show the toast"
- J16: n/a: no failed request the page handles differently
- J17: n/a: no variants
- J18: n/a: no staging terms
- J20: n/a: no test-type labels
- J25: "Pattern to copy: the soft delete and its audit row"
- J26: "button for 5 seconds"
- J27: n/a: afk
- J28: "Should list only archived recipes"
- J29: "Each row's actions menu has an"
- J30: "`tests/test_archive.py::test_archives_items` passes."
- J31: n/a: no criterion states a measurable outcome
- J32: n/a: not a bug
- J15: n/a: every criterion traces to Required behavior
