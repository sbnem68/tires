# Agent playbook — how to prove a fix, and what the email outage taught

Every entry in `AGENT_LOG.md` is written for the agent who was there. This file is written for the agent
who wasn't. It is organised by **symptom**, not by date, because the next agent arrives holding an error
string and not a timestamp.

Read this before you re-diagnose anything that has already failed once. If you are about to change a
credential, a transport, or a provider setting because something "isn't sending", start at
[CASE-001](#case-001--no-mail-leaves-the-host-2026-12-28) and read the falsification table first.

Two habits this file exists to enforce:

- **A class-name error is evidence about a layer, not about a value.** `OSError` and
  `SMTPAuthenticationError` point at different layers, and only one of them is about your password.
- **"Sent" is a claim; "delivered" is evidence.** Name which rung of the ladder you are standing on
  before you tell anyone it works.

---

## Start at the symptom

Find the literal thing you are looking at, then follow the link. Quoted strings are exact.

| What you are seeing | Where the answer is |
|---|---|
| `Mailbox saved, but the last send failed (OSError)` on `/admin/settings` | [CASE-001](#case-001--no-mail-leaves-the-host-2026-12-28) — the host refuses SMTP at the network |
| A lead's Emails panel says failed, `Transport said: OSError` | [CASE-001](#case-001--no-mail-leaves-the-host-2026-12-28) |
| `/api/health` reports `"delivers": false` | [CASE-001](#case-001--no-mail-leaves-the-host-2026-12-28); the ladder below says what would make it true |
| `resend HTTP 401` / `postmark HTTP 401` | [CASE-001 traps](#the-traps-that-cost-the-most-time) — the password box probably still holds the old SMTP password |
| `resend HTTP 403` naming a domain | [CASE-001](#case-001--no-mail-leaves-the-host-2026-12-28) step 1 — the From domain is not verified with that provider |
| Emails show `status: "skipped"` for a shop | [The traps](#the-traps-that-cost-the-most-time) — that is a demo-shop guard working, not a fault |
| A shop's confirmation card shows a different listing than the request | [DEF-001](#open-defect-register) — known, reproduced once, not fixed |
| A driver is quoted used tires they never asked for | [DEF-002](#open-defect-register) — known, not fixed |
| Desk alerts arriving at an address nobody explained | [DEF-003](#open-defect-register) — known, unexplained, not fixed |

If your symptom is not in this table, add it when you solve it. That is the whole maintenance model.

---

## CASE-001 — no mail leaves the host (2026-12-28)

**Status: resolved.** Recorded in `AGENT_LOG.md` as AG-0257 (diagnosis) and AG-0258 (fix and proof).
The living configuration page is [`EMAIL_SETUP.md`](EMAIL_SETUP.md).

### What a stopped send looks like, in the order the signals arrive

1. The desk composes the message and the pipeline runs to completion — the lead still moves through
   confirmation, quote, booking and completion. Nothing about the product logic fails.
2. `email_messages` gets a row with `status = "failed"` and `error = "OSError"`, with the full body
   readable in the lead's Emails panel.
3. `/admin/settings` says *"Mailbox saved, but the last send failed (OSError). Email is not verified as
   delivering."*
4. `/api/health` reports `email: {"transport": "smtp", "configured": true, "delivers": false}`.

Note what is **not** in that list: any host, any port, any `535`, any provider response. The absence of
those is the diagnostic.

### The falsification table

This is the part worth copying. Each row is a hypothesis someone would reasonably hold, the observation
that would have confirmed it, and what was actually seen.

| Hypothesis | What it predicts you would see | What was seen | Verdict |
|---|---|---|---|
| The password is wrong | `SMTPAuthenticationError`, and the server's `535 authentication failed` | The bare class name `OSError`, no code, no host | Ruled out — the SMTP conversation never began |
| The username is wrong | Same as above, an authentication refusal | The username held the literal `resend` (a value from Resend's SMTP instructions, not a Gmail login) and was corrected to the full address; the send failed identically before and after | Ruled out — the fix changed nothing, which is itself evidence |
| The port or TLS choice is wrong | A timeout, or an SSL/TLS handshake error | Neither appeared | Ruled out |
| The provider is refusing the sender | A provider response code, a bounce, a rejected message | No provider was involved: `smtp` talks to the mailbox host, and the socket was refused before any conversation | Ruled out |
| The host's network refuses outbound SMTP | A socket-level refusal, identical across any credential change, and documented by the host | Exactly that, and Railway states it: *"SMTP is only available on the Pro plan and above. Free, Trial, and Hobby plans must use transactional email services with HTTPS APIs"* ([Railway, outbound networking](https://docs.railway.com/networking/outbound-networking)) | **Confirmed** |

The generalisable rule sits in the first row. A stored error that is only a class name still tells you
which layer failed: `OSError` is below the protocol, authentication errors are above it. Read the class
before you touch the value.

### The fix, and why the order matters

The fix is a transport, not a credential: an HTTPS API on port 443, which no hosting plan blocks.

1. Create the sending domain with the provider and add the DNS records it prints. Verify. For
   `tires4today.com` this was Resend at `us-east-1`, verified in about two minutes after four records
   were added by hand at Hostinger, which does not support the provider's one-click setup: `TXT` at
   `resend._domainkey` (DKIM), `MX` at `send` → `feedback-smtp.<region>.amazonses.com` priority 10,
   `TXT` at `send` = `v=spf1 include:amazonses.com ~all`, and `CNAME` at `rsend`.
2. Create the API key **after** the domain reads verified, and scope it to that domain with sending
   permission only. A full-access key in a shared settings row is the wrong object to create.
3. Set Transport to the HTTPS option on `/admin/settings`. The password field relabels to "API key /
   server token" — that relabel is your confirmation you are on the right transport.
4. Save, then press **Send a test**, and read the answer rather than the colour of the panel.

Doing 2 before 1 is what makes a working setup look like a credential bug. Doing 4 without reading the
answer is what makes an agent report a fix it never observed.

### The verification ladder

Six rungs, ascending by how much they actually prove. This is the single most useful thing in this file.

| Rung | Signal | What it proves |
|---|---|---|
| 1 | The code composed a message | Nothing about delivery |
| 2 | A row exists in `email_messages` | Nothing about delivery — that is a log of intent |
| 3 | The app records `status: "sent"` | The app handed the message off without an exception |
| 4 | The transport returned 2xx — `Accepted by the transport (resend)` | The provider took it. Still not an inbox |
| 5 | The provider's own log says `delivered` | The receiving server accepted it |
| 6 | The recipient confirms it is in the inbox | Delivery, as a human defines it |

An app-side `sent` is rung 3, and this is exactly where an agent overclaims. When you report a fix,
name the rung: "the panel shows sent" and "the provider log shows delivered" are different sentences and
only one of them is finished. For the record, the AG-0258 walk reached rung 5 on all eight of its
messages, and rung 4 on the test send — Sam's three inboxes are where rung 6 gets confirmed.

### The traps that cost the most time

- **`api_key()` prefers the saved password over the environment.** In `backend/email_settings.py` the
  lookup order is saved password, then `RESEND_API_KEY`, then `POSTMARK_SERVER_TOKEN`, then
  `SMTP_PASSWORD`. So an environment key does not rescue a stale password in the settings row, and
  switching to an HTTPS transport with the old SMTP password still in place produces `401` rather than a
  fallback. If you see a `401`, look at the row before you look at the environment.
- **A demo shop's mail can be deliberately skipped.** A `status: "skipped"` row for a demo shop is the
  demo guard working, not the transport failing. Check the status value before you debug a send that was
  never attempted.
- **A stale row is not a live bug.** The offer/size mismatch in [DEF-001](#open-defect-register) persists
  on an old lead and does not reproduce on a fresh request. Reproduce on a new object before you go
  reading code, or you will chase data that was written wrong weeks ago.
- **A live credential must never travel through anything that can echo it.** While saving the Resend key,
  a form call was issued against an undefined element reference and the validation error echoed the key
  into tool output. Every key created in that window was revoked immediately and replaced. Assume any
  value you pass to a form, a command, or an API client can come back at you in an error message.

### What would have short-circuited this

Reading the *stored error name* first, before touching credentials. The name was available the whole
time, it ruled out the password by itself, and it took a full session of settings changes to arrive at
it. When a failure is recorded, read the recorded failure before forming a theory about it.

---

## The walk — proving a mail-touching change end to end

A transport change cannot be proven from the settings screen. It has to be proven by a real order, and
the path is not discoverable from the UI. This is the eight-step pass, with the clicks that cost a
session to find. Test identities used throughout, all of which are already published in this repository:
driver `tech@tires4today.com`, desk owner `sam@tires4today.com` and `atireok@gmail.com`, demo Hamilton
South shop `sbtheg17@gmail.com`.

1. **Submit a fresh request** as the driver through the public wizard: Hamilton, any vehicle, the tire
   size you want, buy 2, a price ceiling, postal code, radius. Note the reference it returns (for
   AG-0258 this was `2D3A02F2`). Use a **fresh** request rather than an old lead, so you are testing
   composition and not stored data.
2. **Read the desk alert.** Signed in as the owner, the lead should carry a request confirmation to the
   driver and a desk alert to each named account address.
3. **Ask a shop — it is two steps.** On the lead, **Ask this shop** turns the panel into "Asking <shop>",
   and only then does **Send request to shop** exist. Clicking once and walking away sends nothing.
4. **Open the shop's own link and confirm.** The shop confirms from its `/shop/<token>` page: pick the
   appointment slot, then answer the availability question. Both clicks are needed; the second is what
   takes the lead out of the desk's waiting queue.
5. **Check the quote exists, then use Copy quote link.** The desk will not test the driver's path for
   you. **Copy quote link** gives you the exact URL the driver was emailed, which is the only honest way
   to walk their side.
6. **Accept as the driver** from that link. The page then says the desk is booking the visit.
7. **Book and release on the desk.** This issues the arrival code and sends two messages — the driver's
   directions and the shop's booked-visit notice — and it reports per recipient. Read those two
   statuses; they are the ones that were failing in the original incident.
8. **They came.** This closes the loop and records the install the shop is billed for, with the all-in
   price and the referral.

Then verify at the provider, not in the app: the message log should show every one of those as
`delivered`. The AG-0258 pass produced eight messages — driver confirmation, two desk alerts, the shop
ask, the quote link, booking directions, the shop visit notice — and all eight reached rung 5.

---

## Rules of evidence for agents

1. **Read the recorded error before forming a theory.** The class name alone usually separates the
   layers.
2. **Never claim delivery from an app-side "sent".** Say which rung you reached.
3. **Reproduce on a fresh object before blaming code.** Old data is not a live defect.
4. **A fix you observed once is a fix you have not observed.** The test send and the eight-message walk
   exist because one green panel is not enough.
5. **Credentials never travel through anything that can echo.** Not a command, not a form call with an
   unverified reference, not an error message you cannot control.
6. **A fix that needs a credential or a paid plan is not yours to make.** Document it, name the exact
   next action, and hand it to Sam. AG-0257 is the model: it found the cause, proved it, and changed
   nothing it was not authorised to change.
7. **Distinguish a guard from a fault.** A skipped send and a refused send are different outcomes with
   different owners.

---

## Open defect register

Each defect has a stable id so log entries can cite it and agents can claim it without rewriting
history. To take one, add a row to Active Claims citing the id.

| Id | Defect | Evidence | What is not known |
|---|---|---|---|
| **DEF-001** | A shop's confirmation card can show a different listing than the request it is answering — seen as a 205/55R16 header against a 225/65R17 used $82 listing | Live on old demo lead `833F6332` (`833f6332-11a9-4c7a-85a1-cd398e48931a`); did **not** reproduce on a fresh request (`2D3A02F2`), where the card correctly read Pair · Kumho 205/55R16 · $136.00 all in | Whether the bad row is historical seed or a composition path that still fires under some conditions. Start from the stored offer, not the render |
| **DEF-002** | Used tires are presented as matching, and a driver who did not opt into used can be quoted a used pair | Observed during the AG-0257 walk on a new-tire request | Whether the quote or the offer filter is the right place to gate it |
| **DEF-003** | Desk alerts reach `atireok@gmail.com` in addition to `sam@tires4today.com`, and no record establishes that the second address is intended | Every desk alert in the AG-0258 walk was delivered to both | Whether it is a configured account, a leftover test address, or a hardcoded recipient. Confirm with Sam before changing delivery |

DEF-001 through DEF-003 were all found by walking the product as a user would, not by running tests. The
suite was green through every one of them. That is the argument for the walk in the section above.

---

## Adding a case

When you solve something that took real effort, add a case here rather than only to the log. Copy this
shape:

- **CASE-00N — the symptom in one line (date).** Status: resolved / open.
- What it looks like, in the order the signals arrive.
- A falsification table: hypothesis, what it predicts, what was seen, verdict.
- The fix, in order, with why the order matters.
- Which rung of the ladder verified it.
- The traps, and what would have short-circuited it.

Then add a row to the symptom table at the top. A case nobody can find by its own error message is a case
that will be diagnosed twice.
