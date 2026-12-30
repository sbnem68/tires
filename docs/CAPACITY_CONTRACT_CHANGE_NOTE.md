# Pending change note: capacity attestation on booking

**Audience:** admin client team. **Status:** pending, not yet released. **Applies to:** `POST /api/admin/leads/{lead_id}/booking`.

## What changes

Booking a visit for a shop whose day is full, whose recorded capacity is zero, or whose capacity was never recorded now requires the operator to attest that the shop confirmed the visit, and to say how. The backend refuses the booking otherwise with 409.

The reason is commercial, not bureaucratic: the old behaviour let a booking through on an unset capacity by treating the operator's action as implicit shop confirmation. That books a driver into a bay the shop may not have, which is the failure that costs a shop relationship and a driver. The attestation makes the exception deliberate and auditable instead of invisible.

## Request contract

`POST /api/admin/leads/{lead_id}/booking`, JSON body. Existing fields (`appointment_at`, `note`) are unchanged. Three fields now matter together:

| Field | Type | Required when | Meaning |
|---|---|---|---|
| `override_capacity` | boolean, must be literal `true` | Day is full, or capacity is 0, or capacity is unset | The operator is deliberately overriding the capacity gate. |
| `shop_confirmed_capacity` | boolean, must be literal `true` | Same as above | The shop itself confirmed it can take this specific visit. |
| `note` | string, nonempty after trimming | Same as above | How the confirmation was obtained. Recorded on the lead, truncated to 500 characters. |

All three are required together. Any two, or a string `"true"`, or a whitespace-only note, is refused. Sending all three when the day has room is harmless but pointless; the override is only evaluated when the gate is triggered.

Bookings at a shop with a positive recorded capacity and room that day need no new fields and behave exactly as before.

## Responses

Success is unchanged: 200 with the serialized lead state.

The new refusals are 409 with the standard `{"detail": "..."}` body. Two forms, distinguished by whether the shop's capacity is missing/zero or merely used up:

- Zero or unset capacity: `"The shop has zero or unknown recorded capacity. Confirm the visit with the shop and supply override_capacity, shop_confirmed_capacity and a note."`
- Full day: `"<Shop name> already has <booked>/<capacity> installs booked on <YYYY-MM-DD>. Confirm the visit with the shop and supply override_capacity, shop_confirmed_capacity and a note."`

Client handling: show the detail text to the operator as-is. It already tells them what to do. Do not auto-retry with the override fields set; the attestation must come from a person who actually spoke to the shop, or the audit trail becomes fiction.

## Audit trail

When an override is accepted, the lead records a `booking_capacity_override` event with actor, the note, and a payload containing `shop_id`, `capacity`, `booked`, `date` and `shop_confirmed: true`, followed by the normal `booking_confirmed` event. Support and finance can therefore reconstruct why a booking was allowed through a full day.

## Client work required

1. On a 409 from this endpoint, detect the capacity message and surface an override control: a confirmation checkbox ("The shop confirmed this specific visit"), a required note field, and a submit that sends all three fields.
2. Do not pre-check or remember the confirmation between bookings. Each override is a separate attestation.
3. Keep the ordinary booking path free of these fields.
4. If the client displays capacity anywhere, treat "0" and "unknown" the same way: both block without an override.

## Rollout order

1. Deploy backend with migration `0029_price_not_showing_nudge` applied first.
2. Deploy the client change with or immediately after. Between the two deploys, an old client will receive 409s on full, zero or unknown-capacity bookings and show a generic failure; no data is corrupted, and the booking simply does not happen.
3. Tell the desk before the deploy, not after. Their first encounter with this should not be an unexplained refusal.

## Verification available to you

- `backend/tests/test_conversion_gap_fixes.py` — unset capacity refused, explicit zero refused, incomplete override refused, full override accepted.
- `backend/tests/test_ag0272_hardening_and_relay.py` — parametrized zero/unknown refusal and the recorded event.
- `backend/tests/test_concurrent_booking_last_slot.py` — two real PostgreSQL sessions racing for the last slot; exactly one booking commits. Mutation-tested by removing the shop row lock, which makes both bookings succeed.
