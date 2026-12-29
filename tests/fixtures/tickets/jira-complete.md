<!-- Audience: team. DRAFT or READY; deleted on release. -->
# As an admin, I can see every open hold

**Issue Type:** User Story

**Original Estimate:** 12

## Description

Admins see every open hold on the holds page, newest first, so they can
work the oldest ones before a term starts. This is part of the holds
feature.

h3. Blocked by
PROJ-2: the holds project and its empty page

h3. Current behavior
The *Holds* menu item opens an empty page. The page component exists in
{{holds.component.ts}} but asks for no data.

h3. Required behavior
* An admin reaches the page from the *Holds* menu item; only the Admin role sees it.
* The page lists open holds, newest first, each with the student's name, the hold type, and the date placed (see {{hold-list-mockup.png}}, source {{hold-list-mockup.html}}).
* With no open holds, the page says "No open holds."
* When the holds can't be loaded, the page shows the toast "Holds couldn't be loaded. Try again."
* Not included: releasing a hold (PROJ-4 does that).

h3. Technical requirements
* *GET /api/holds?status=open* returns the open holds, newest first, as the hold list shape the release page also reads.

h3. Implementation guide
*Read these first:*
* {{holds-client/src/app/holds/holds.component.ts}}
* {{holds-api/src/main/java/edu/example/holds/HoldService.java}}
* {{holds-api/src/main/java/edu/example/holds/HoldController.java}}

Copy the list pattern in {{HoldController.java}}: the service returns the
rows and the controller maps them. Sort in the query, not in the browser,
so a page of 500 holds still arrives in order.

{code:java}
// holds-api/src/main/java/edu/example/holds/HoldService.java
List<Hold> openHolds() { return repo.findByStatusOrderByPlacedDesc("OPEN"); }
{code}

{code:javascript}
// holds-client/src/app/holds/holds.component.ts
holds$ = this.service.openHolds();
{code}

Automated tests: a service test with two seeded holds, and a component
test with the service stubbed.

h3. Test criteria
* Should return open holds newest first from the service.
* Should leave released holds out of the service's list.

h3. Manual testing setup
1. As an admin, seed two open holds placed a day apart to see the "list" frame (Should list open holds newest first).
2. Release every hold to see the "empty" frame (Should show "No open holds." when there are none).
3. Block the request URL /api/holds in the browser's developer tools (*Network* tab, *Block request URL*) to see the "error" frame (Should show the toast "Holds couldn't be loaded. Try again." when the holds can't be loaded).

## Acceptance Criteria

* Should list open holds newest first.
* Should show "No open holds." when there are none.
* Should show the toast "Holds couldn't be loaded. Try again." when the holds can't be loaded.
* Should show the Holds menu item to admins only.

## Sub-tasks

### 1. Holds endpoint returns open holds newest first

**Original Estimate:** 6

The endpoint the page reads, as its own step so the page task has data to
show.

*Current behavior:* no endpoint returns holds.

*Required behavior:*
* The endpoint returns open holds, newest first.
* Not included: the page (task 2).

*Implementation guide:* the service and controller parts of the parent's guide.

*Criteria met:*
* Test: Should return open holds newest first from the service.
* Test: Should leave released holds out of the service's list.

*Merge check:* call the endpoint with two seeded holds and see them newest first.

### 2. Holds page lists open holds

**Original Estimate:** 6

*Blocked by:* 1

The page that shows the endpoint's holds, with its empty and error states.

*Current behavior:* the page is empty and calls nothing.

*Required behavior:*
* The page lists the endpoint's holds, with the empty and error states.

*Implementation guide:* the front-end part of the parent's guide.

*Criteria met:*
* Should list open holds newest first.
* Should show "No open holds." when there are none.
* Should show the toast "Holds couldn't be loaded. Try again." when the holds can't be loaded.
* Should show the Holds menu item to admins only.

*Merge check:* open the page as an admin with two seeded holds.

## Attachments

* hold-list-mockup.png: the list, empty, and error frames
* hold-list-mockup.html: its source

## Review

Breakdown: One issue: one behavior, 12h, no reuse found (rules 2, 5).
Cold read: pass, 0 questions, 1 assumption, sonnet
- Assumption (Implementation guide): the repository method name follows Spring Data's derived-query naming

### Ungrilled required behavior
* The error toast when the holds can't be loaded, from the list pattern in HoldController.java

### Unbacked choices
* No precedent: chose sorting in the query over sorting in the browser because a page of 500 holds must still arrive in order.

### Backed details
* Controller maps the service's rows: holds-api/src/main/java/edu/example/holds/HoldController.java

### Estimate
* Task 1: Orient 1 + Implement 2.5 (a derived query and one mapping) + Tests 1 + Verify 0.5 + Manual 0.25 = 5.25h, rounded 6h
* Task 2: Orient 0.5 + Implement 2.5 (copy the list pattern, two states) + Tests 0 + Verify 0.5 + Manual 1.5 = 5h, rounded 6h

### Judgment evidence
* J1: "Admins see every open hold on the holds page, newest first"
* J2: "With no open holds, the page says"
* J3: D1
* J4: n/a: no choice here passes the ADR test; the one pick is in Unbacked choices
* J5: "returns the open holds, newest first, as the hold list shape the release page also reads"
* J6: holds-client/src/app/holds/holds.component.ts
* J7: "Not included: releasing a hold (PROJ-4 does that)."
* J8: n/a: no shared code changes; the page and endpoint are new
* J9: n/a: the deploy is standard, so no Deployment line
* J10: n/a: no always rule applies and nothing deviates
* J11: "see {{hold-list-mockup.png}}"
* J12: n/a: the one ungrilled behavior is listed in Review
* J13: n/a: each Implement estimate and its reason are on its Estimate line above
* J14: n/a: the Breakdown line above records the one-behavior call
* J15: "Should list open holds newest first."
* J16: "Admins see every open hold on the holds page"
* J17: "Should leave released holds out of the service's list."
* J18: "as the hold list shape the release page also reads"
* J19: "Should list open holds newest first"
* J20: "This is part of the holds feature."
* J21: "PROJ-4 does that"
* J22: n/a: no test criterion carries a label
* J23: "see {{hold-list-mockup.png}}, source {{hold-list-mockup.html}}"
* J24: "seed two open holds placed a day apart"
* J25: "Sort in the query, not in the browser, so a page of 500 holds still arrives in order."
* J26: "Sort in the query, not in the browser"
* J31: n/a: no criterion states a measurable outcome
* J32: n/a: not a bug
* J33: n/a: the binding sections name only the mockup attachments
