# Conversion and integrity hardening

This describes what was taken from the local review patch, what was deliberately left out and why, and
the gates before release. It is not a launch approval or a deployment.

The product promise is unchanged: a driver's request saves before any email is attempted, and no screen
here implies locked stock, a booking or a delivery time.

## What landed

- **A saved lead is never lost to a delivery problem.** Lead creation commits a `lead_notification_jobs`
  row in the same transaction as the lead (migration `0027`). A worker retries undelivered handoffs with
  bounded exponential backoff, and the operator desk shows requests whose notification needs attention
  with a direct link to each one. `LEAD_NOTIFICATION_WORKER=off` disables the worker on an instance; at
  least one instance must leave it on for recovery. Postgres row locks stop two workers sending the same
  job at once.
- **A retry cannot double-send to the driver.** Driver confirmation and operator alert emails now carry
  dedupe keys, so retrying an operator-alert failure does not re-send the driver's confirmation.
- **Subscriber bookkeeping is isolated.** Its database errors run inside a savepoint, so they cannot roll
  back a valid driver lead.
- **Sign-in links are never built from a request header.** A link base is only used when it is a
  configured HTTPS origin; the request's host is a fallback only for local/preview transports that do
  not reach an inbox. If a deployment has real mail and no usable origin, the portal says sign-in is
  temporarily unavailable instead of mailing a link to an address it cannot vouch for.
- **One-use links are spent once.** Redemption locks the link row, so two simultaneous clicks cannot
  both create a session.
- **Bearer URLs never become attribution.** Private routes (`/access`, `/shop`, `/q`, `/r`) and
  unapproved query parameters are refused as landing or referrer URLs, on the frontend and when the API
  accepts a lead or an interest registration. Records written by older builds are cleaned as they are
  read.
- **Public admission counts atomically.** The check and the count happen under one lock, so concurrent
  requests cannot all take the last slot. Rate-limit state is also capped, so a run of unique callers
  cannot grow it for the life of the process.
- **Forwarded addresses can be trusted precisely where declared.** With `TRUSTED_PROXY_CIDRS` set, only
  a peer inside those networks may speak for a caller, and the chain is read from the trusted side, so a
  forged prefix cannot buy a fresh count. Left unset, the previous behaviour is kept on purpose: the
  first forwarded entry is used, which keeps per-driver counting working on a host that terminates TLS
  for the app.
- **Public-address repair needs a named origin.** Automatic replacement of the stored public address is
  only possible for an exact HTTPS origin listed in `PUBLIC_APP_TRUSTED_ORIGINS`. A request `Host` and a
  health response are not proof of domain ownership, so neither alone can redirect every link the
  product sends. Only `https` origins are candidates.
- **A release cannot silently outrun its schema.** `/api/health` refuses a database whose migration
  revision does not match the image, so a skipped or failed migration fails the health check instead of
  serving code against an older schema.
- **Model metadata matches the migrations.** Two offer indexes created in `0005` and the `shop_nudges`
  `payload` column type (`json`, created in `0016`) are now described accurately, so autogeneration does
  not propose dropping indexes or changing a type. `alembic check` reports no new operations.

## Deliberately not taken

- **Postgres-backed shared rate-limit counters.** The patch added a `throttle_buckets` table and made
  every public write a database round trip. This is a single-service deployment, so an in-process
  counter is already accurate, and adding a database dependency to the lead route would let a database
  hiccup refuse real drivers - a conversion loss for no present gain. Revisit together with the decision
  to run more than one worker or instance, and design the failure mode at the same time.
- **Counting every request against the immediate peer by default.** In the patch, unconfigured proxy
  trust meant all traffic behind the host's proxy shared one bucket, so twenty submissions in ten
  minutes would have rate-limited every driver together. The strict mode is kept as an opt-in instead.
- **Removing migrations and seeds from the start command.** The patch made startup read-only and moved
  migrations to a separate step. That is a defensible direction, but it changes how every deploy is
  run and can take the site down if the step is skipped. It needs its own approved change with a
  rehearsed runbook, not a ride-along in a hardening patch.

## Release gates

1. Get the existing deployment and migration approvals, and back up the target database.
2. Review migration `0027`. It only adds `lead_notification_jobs` (with default-deny RLS, matching
   `shop_applications`) and its pending-job index. The application database role must be able to use the
   table; an RLS-bound role without a policy cannot process jobs. A downgrade deletes pending jobs, so
   drain or export them first.
3. Confirm `PUBLIC_APP_URL` is the approved HTTPS origin and that the mail transport is real. Check the
   effective email settings on the owner settings screen. In production, console or disabled mail keeps
   jobs pending rather than treating a log line as delivery.
4. If the app runs behind a proxy it can name, set `TRUSTED_PROXY_CIDRS` to the real ingress networks
   and turn Uvicorn's proxy-header handling off in that deployment. If it does not, leave it unset.
   Either way, exercise the real ingress before production traffic; these limits are not a substitute
   for upstream traffic controls.
5. Confirm at least one instance runs the notification worker, then in staging exercise a request, a
   mail failure and its recovery, a desk follow-up, a one-use link, and the rate limits. Contact no real
   customer or shop while testing.

## Known limits

- Delivery is **at least once**. If the provider accepts a message and the process dies before the
  database commit, a later retry can duplicate it. Provider-side idempotency and watching the email log
  are the mitigations.
- The worker does not backfill jobs for leads captured before this change. Review historical leads and
  unsent email records separately; do not replay old messages blindly.
- Previously stored database rows, sent emails, browser history and logs are not cleaned by this change.
  Review retention, access and any credential rotation separately.
- Auth rate limits still allow guesses already in flight when the limit trips.
- In-process counters are per worker. They stay accurate only while the deployment runs one.
