# Offers CSV

One row per offer, one tire size per row. Use `offers_template.csv` for the header.

- `shop_slug` must be an existing shop with status `active`, capacity above 0 (and `sells_used_tires` for used offers).
- `package_type`: `pair` or `set_of_4`. `brand_tier`: `semi_known` or `well_known`. `condition`: `new` or `used`.
- `price_all_in` in dollars. The five `includes_*` columns must all be `yes`.
- Dates are `YYYY-MM-DD`; the offer is visible through the end of `valid_until`.

Admin calls (send `Authorization: Bearer $ADMIN_TOKEN`; routes are disabled if `ADMIN_TOKEN` is unset):

    # preview: validates every row, writes nothing
    curl -X POST --data-binary @offers.csv $HOST/api/admin/offers/import
    # save valid rows as DRAFTS (never published automatically)
    curl -X POST --data-binary @offers.csv "$HOST/api/admin/offers/import?confirm=true"
    # publish one draft (re-runs every rule) / pause it
    curl -X POST $HOST/api/admin/offers/<id>/publish
    curl -X POST $HOST/api/admin/offers/<id>/pause
    # list drafts
    curl "$HOST/api/admin/offers?status=draft"

Public matching: `GET /api/public/offers?city=hamilton&need=buy_4_tires&size=205/55R16[&condition=new][&max_price=700]`.
