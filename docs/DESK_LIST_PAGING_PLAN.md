# Desk list paging: checklist for the next agent

Status: **not built.** This is the remaining half of audit finding #17. The honesty half landed in
`2f12971` (PR #168): the chase and alternative queues now filter a shop's answer before they trim to
a hundred rows, and every bounded desk section reports `shown_limit` and whether it is `truncated`.
What is missing is the ability to reach anything past the first hundred.

Read with `docs/SHOP_EXPERIENCE_STATUS_LOG.md` (finding 17), `AGENT_LOG.md` AG-0317 and AG-0318, and
`backend/relay.py`.

## What is wrong today

- `relay.queue` returns each section as a bounded list. `MAX_ITEMS` is 100. Nobody can ask for row
  101 of anything.
- `relay._visits_to_reconcile` still applies `.limit(MAX_ITEMS)` **before** its own post-filter
  (install outcome, check-in discrepancy, past-due booked visits), so it can under-report with no
  flag at all. This is the worst of the three, because the filter runs in Python on a page rather
  than across the set.
- `queue.counts` is derived from the trimmed lists. That is honest about what the screen shows and
  is what `desk.today`'s headline, `calls_now` and `one_email` are computed from, so it must not be
  silently repurposed as a total.
- There is no sort or filter by appointment, and no handling of records whose appointment is
  missing, which the audit calls out explicitly.

## Checklist

1. **Fix the filter order in `_visits_to_reconcile` first.** Move the install and check-in
   predicates into SQL (`NOT EXISTS` against installs, `Lead.checkin_response` comparisons) so the
   limit applies to qualifying rows. Do not ship paging on top of a query that hides rows before it
   filters; paging the wrong set only makes the wrong set navigable.
2. **Decide the shape before writing code.** Either add per-section `limit`/`offset` query
   parameters to `GET /api/admin/desk`, or add a dedicated paged route per section
   (`/api/admin/relay/awaiting?offset=`). The second is the smaller change: the desk payload is a
   snapshot of a day, and paging inside it means twelve sets of parameters on one call. Record the
   decision in the entry either way.
3. **Keep `counts` meaning what it means.** `counts` stays "rows the screen has". Add `totals`
   beside it when a real `COUNT` becomes available, and keep `shown_limit` and `truncated` for the
   clients that already read them. `desk.today` merges its own `truncated` flags into the queue's
   map; update both or the screen will disagree with itself.
4. **Make `truncated` exact where you can.** Today it is "more than a hundred exist, exact for the
   two `desk.today` lists that fetch one extra row, inferred for the queue sections". Once the
   predicates are in SQL, a `COUNT` makes it exact everywhere. Say which sections are exact in the
   entry.
5. **Add appointment sort and filter, including the empty case.** The audit asks for sort/filter by
   appointment before limiting, and for exceptional records with no appointment to be kept rather
   than dropped. A null appointment must sort somewhere defined and must be reachable by filter, not
   silently excluded.
6. **Frontend: page controls per section, and keep the tile honest while unpaged.** `AdminDeskPage`
   renders `100+` from `truncated.awaiting_shop`; that must stay truthful until the section is
   actually pageable. Page changes must refresh quietly rather than unmount behind the full-page
   skeleton - the same defect fixed for the offer composer in AG-0316.
7. **Tests to write, not duplicate.** `backend/tests/test_desk_truncation_honesty.py` already covers
   the filter-before-trim regression and the truncation flags; extend that file rather than starting
   a second one. New coverage needed: row 101 is reachable; a page past the end is empty and says
   so; sorting by appointment puts a null-appointment record in a defined place and filtering for it
   finds it; `_visits_to_reconcile` returns a due visit that sits beyond the first hundred released
   leads (the regression test for item 1). Frontend: a page control that requests the next page and
   renders the older row.
8. **Acceptance before claiming the finding closed.** Counts, pagination, appointment sort and
   filter, and missing-appointment records all present and tested; the `100+` tile agrees with the
   real total; the mutation check for the filter order still fails when the order is reverted.

## Gotchas

- `_awaiting_shop` now scans all open unconfirmed leads for the city instead of a hundred-row page.
  That was accepted deliberately in AG-0317 because the set is bounded by desk throughput, but
  paging should reintroduce a bound through SQL-side filtering rather than by moving the trim back
  in front of the filter.
- `desk.today`'s headline branches on the queue's trimmed lists (`if unquoted`, `elif accepted_to_book`
  and so on). Paging a section changes what is in the first page, so re-read those branches before
  changing the default order.
- `relay.MAX_ITEMS` is also the cap used by the rotation and fairness queries; do not repurpose it
  as a page size without checking those call sites.
