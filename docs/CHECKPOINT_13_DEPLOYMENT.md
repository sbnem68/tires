# Checkpoint 13 — WordPress embed and deployment

Checkpoint 13 asks for four things: a production deployment on an approved host and custom domain, a
production database separate from staging, a WordPress iframe and shortcode for embedding the match page,
and a tested embed with a working production lead flow.

Three of the four cannot be performed from this repository without Sam's explicit approval, and the
roadmap forbids them outright until he gives it. So this document does two jobs: it records what has been
built and what has not been run, and it is the runbook an operator follows once approval exists.

**Nothing in this document has been executed.** No deployment, no production database, no DNS change, no
migration against a hosted database, no WordPress install. The embed code is written and its behaviour is
pinned by a test; everything that touches a live system waits for Sam.

## What exists in code

- `wordpress/tires4today-tire-match/` is a complete WordPress plugin. Activating it registers one
  shortcode, `[tires4today_tire_match]`, which renders the production match page in a frame. It takes
  `city`, `height` and `title` attributes; `city="ottawa"` pins the page to Ottawa, and an invalid slug
  renders nothing rather than a broken frame. Height defaults to 900 pixels and is never rendered below
  320. The frame is titled for screen readers, lazily loaded, and sent with `referrerpolicy="no-referrer"`.
- The embed address is a constant, `https://tires4today.ca/tire-match`, not a setting and not a filter.
  A configurable base is how a staging host ends up embedded on a public page, and the checkpoint's rule
  is that staging data never reaches production results.
- The plugin stores no data, sets no cookie, loads no script of its own and sends nothing to Tires4Today
  beyond the ordinary request the driver's browser makes for the embedded page. The embedded page is the
  same public page anyone can open directly, and drivers never sign in.
- `backend/tests/test_checkpoint13_wordpress_embed.py` pins the parts that can be checked without
  WordPress: the shortcode name the roadmap specifies, the production address, the absence of a staging
  host anywhere in the plugin, the escaping and slug validation, and the frame attributes that keep it
  from being a bare pasted iframe.
- The plain iframe option needs no plugin at all and is documented below for a site that will not install
  one.

## What has not been done

- **No production deployment.** No Railway production service, no custom domain, no DNS record, no TLS
  certificate.
- **No production database.** No PostgreSQL instance created, no migration run against one, no data
  loaded. Staging still runs on its own Railway host and its own Supabase database.
- **No WordPress install and no live embed test.** The plugin has never been activated on a real
  WordPress site, so its rendering is proven by its own source and the test, not by a browser.
- **No production lead flow.** No lead has been submitted against a production host, so the operator
  alert path is untested there.
- **Tax settings are not verified.** The roadmap makes Sam's tax verification a precondition of this
  checkpoint; `tax_components_verified` is still the gate that has to be set deliberately.

## Prerequisites Sam has to supply or approve

1. Explicit approval to deploy, naming the host and the domain.
2. The custom domain, and access to its DNS.
3. A production PostgreSQL database, separate from staging. Railway's own PostgreSQL service is the
   shortest path; any managed PostgreSQL works.
4. Real SMTP credentials for production. Without them the production notification transport fails closed
   and no operator alert is sent, which would make the lead flow look broken when it is only unconfigured.
5. `ADMIN_TOKEN` and `ADMIN_EMAILS` for the production admin routes.
6. Tax settings verified, then marked verified.

## Deployment runbook

Nothing below may run before item 1 above. Each step is written so it can be checked rather than assumed.

### 1. Production database first

Create the production PostgreSQL instance before the service, so the service never starts against a
missing database. Record its host and database name somewhere other than this repository. Staging and
production must not share a database: the roadmap calls that out, and `plan.md` records that they did
share one slot earlier in the build.

### 2. Production service

Add a Railway service from this repository with root directory `backend`, pointed at the production
database, with these variables:

| Variable | Production value | Why |
|---|---|---|
| `DATABASE_URL` | the production database | Never the staging connection string |
| `APP_ENV` | `production` | Anything that is not `staging` or `development` is treated as production, which hides demo data and disables the architecture review endpoint |
| `SITE_INDEXING_ENABLED` | `false` until launch is approved | Indexing is a launch decision, not a deployment side effect |
| `CORS_ORIGINS` | the public site origin | The WordPress page calls nothing directly, but the site itself does |
| `ADMIN_TOKEN` | a fresh secret | Admin routes are disabled when unset |
| `ADMIN_EMAILS` | Sam's address | Admin sign-in allowlist |
| `NOTIFY_TRANSPORT` | `smtp` | The default in production is `none`, which records that a message was skipped |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_USE_TLS` | real credentials | Driver confirmation and operator alert |
| `EMAIL_FROM` | `Tires4Today <no-reply@tires4today.ca>` | Sending identity |
| `OPERATOR_ALERT_EMAIL` | where leads should land | Falls back to `ADMIN_EMAIL` |
| `PUBLIC_APP_URL` | the production origin | Builds the dashboard link in the operator alert |

`railway.json` runs `alembic upgrade head && python seed.py` before starting the API, so the first boot
migrates the empty production database and seeds the market and city metadata. That seed creates no
shops, no offers and no demo rows: demo data is only ever loaded by the explicit
`--with-demo-offers` flag, and `seed_demo_offers` refuses to run outside staging or development.

### 3. Custom domain

Point the domain at the service, wait for the certificate, then confirm `https://<domain>/api/health`
answers 200 and reports the migration head the repository expects and `environment: "production"`. A
health response that says `staging` is a misconfiguration, not a success.

### 4. Production checks before any driver sees it

Run these against the production host and record the answers:

- `/api/health` returns 200, the expected migration head, and `environment: "production"`.
- `/api/public/offers?city=ottawa&need=buy_4_tires&size=205/55R16` returns no demo rows. In production,
  `is_demo` shops and offers are excluded by the single public visibility rule, so any demo brand here is
  a red flag and a stop.
- A city that is not live serves its coming-soon page rather than offers.
- The public pages contain no review bar, no admin links and no analytics.
- `SITE_INDEXING_ENABLED=false` means no page is indexable yet; check the meta tag on the home page.

### 5. WordPress embed

Two options, and a site needs only one.

**Shortcode, preferred.** Zip the `wordpress/tires4today-tire-match` folder, upload it through Plugins >
Add New > Upload Plugin, activate it, then place the shortcode in a page:

```
[tires4today_tire_match city="ottawa"]
```

Or without a city, to let the driver choose:

```
[tires4today_tire_match]
```

**Plain iframe, for a site that will not install a plugin.** Paste this into a Custom HTML block, with
the city changed or the `?city=` parameter removed:

```html
<iframe src="https://tires4today.ca/tire-match?city=ottawa" title="Find tires that fit your vehicle"
        width="100%" height="900" style="border:0;max-width:100%;display:block"
        loading="lazy" referrerpolicy="no-referrer"></iframe>
```

The plugin is preferred because it escapes the address and the title, validates the city slug, and keeps
the height from collapsing; a hand-pasted iframe is where an unescaped attribute comes from.

### 6. Test the embed and the production lead flow

On the published WordPress page, with a real browser:

1. The frame loads the match page and is tall enough that the whole form is reachable without scrolling
   inside the frame.
2. `city="ottawa"` preselects Ottawa; the no-city shortcode lets the driver choose.
3. A submission from the embedded page creates one lead, attributed to the page's city, and the driver
   sees the confirmation the site shows anywhere else.
4. The operator alert arrives at `OPERATOR_ALERT_EMAIL`. If it does not, `NOTIFY_TRANSPORT` or the SMTP
   credentials are wrong; the lead is still saved.
5. The lead appears in the admin inbox and filters by city.
6. No demo shop, demo offer or demo price appears anywhere in the flow.

### 7. Rollback

The deployment is stateless apart from the database, so rollback is: redeploy the previous image, and if
the migration is the problem, `alembic downgrade` to the previous revision after taking a backup. Take the
backup before the first production migration, not after something goes wrong.

## Test criteria, mapped

| Checkpoint criterion | State |
|---|---|
| Approved production site and domain load | Not run: needs approval, host and domain |
| Production database ready and separate from staging | Not run: no instance created; the separation rule is recorded above |
| Lead submission and operator alert work in production | Not run: needs production SMTP |
| WordPress iframe and shortcode work | Code and test only; not activated on a real WordPress site |
| No staging data in production | Enforced in code (demo rows hidden when `APP_ENV=production`, `seed_demo_offers` refuses non-staging) and checked in the runbook; not yet observed on a production host |

Checkpoint 13 is not complete and is not approved. Its code half is built; its deployment half is blocked
on Sam, by the roadmap's own rule.
