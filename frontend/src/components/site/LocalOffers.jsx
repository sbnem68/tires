import { useEffect, useState } from "react";
import { MapPin, Phone } from "lucide-react";
import { fetchOffers } from "@/lib/api";

const money = (cents) => `$${(cents / 100).toLocaleString("en-CA", { maximumFractionDigits: 0 })}`;
const TYPE_LABEL = { winter: "Winter", all_season: "All-season", summer: "Summer", performance: "Performance", unknown: "" };

// Which packages to show for the visitor's need. Undecided visitors see both.
export const packageForNeed = (need) =>
  need === "buy_2_tires" ? "pair" : need === "buy_4_tires" ? "set_of_4" : undefined;

export default function LocalOffers({ city, need }) {
  const [size, setSize] = useState("");
  const [data, setData] = useState(null);
  const [allSizes, setAllSizes] = useState([]);
  const [error, setError] = useState(false);
  const packageType = packageForNeed(need);

  useEffect(() => {
    let cancelled = false;
    setError(false);
    fetchOffers(city.slug, { packageType, size })
      .then((d) => {
        if (cancelled) return;
        setData(d);
        if (!size) setAllSizes(d.sizes);
      })
      .catch(() => !cancelled && setError(true));
    return () => { cancelled = true; };
  }, [city.slug, packageType, size]);

  if (error) return <p className="mt-4 text-sm text-destructive" role="alert">Shop options could not be loaded.</p>;
  if (!data) return <p className="mt-4 text-sm text-muted-foreground" role="status">Loading shop options…</p>;
  if (city.launch_status !== "live") return null;

  return (
    <section className="mt-6" data-testid="local-offers">
      <h4 className="text-base font-bold">Shops near you in {city.name}</h4>
      <p className="mt-1 text-sm text-muted-foreground">
        Every price is all-in installed: tires, mounting, balancing, disposal and taxes.
      </p>
      {data.shops.some((s) => s.is_demo) && (
        <p className="mt-2 rounded-lg bg-amber-100 px-3 py-2 text-xs font-medium text-amber-900" data-testid="offers-sample-notice">
          Test data: these shops are from the prospect list and the prices are made up for testing.
        </p>
      )}
      <label className="mt-3 block text-sm font-semibold">
        Tire size
        <select
          className="t4t-focus mt-1 block w-full max-w-xs rounded-xl border bg-background px-3 py-2 text-base font-normal"
          value={size}
          onChange={(e) => setSize(e.target.value)}
          data-testid="offers-size-filter"
        >
          <option value="">Any size</option>
          {allSizes.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
      </label>

      {data.shops.length === 0 ? (
        <p className="mt-4 text-sm" data-testid="offers-empty">
          No shop has this size listed yet. Try another size.
        </p>
      ) : (
        <ul className="mt-4 space-y-4">
          {data.shops.map((shop) => (
            <li key={shop.slug} className="rounded-xl border bg-card p-4" data-testid="offer-shop">
              <h5 className="font-bold">{shop.name}</h5>
              <p className="mt-1 flex items-start gap-1.5 text-sm text-muted-foreground">
                <MapPin className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />{shop.address}
              </p>
              {shop.phone && (
                <p className="mt-0.5 flex items-center gap-1.5 text-sm text-muted-foreground">
                  <Phone className="h-4 w-4 shrink-0" aria-hidden="true" />{shop.phone}
                </p>
              )}
              <ul className="mt-3 divide-y">
                {shop.offers.map((o) => (
                  <li key={o.id} className="flex items-center justify-between gap-3 py-2" data-testid="offer-row">
                    <div className="text-sm">
                      <p className="font-semibold">
                        {o.brand}
                        {o.condition === "used" && (
                          <span className="ml-2 rounded bg-secondary px-1.5 py-0.5 text-xs font-medium">Used</span>
                        )}
                      </p>
                      <p className="text-muted-foreground">
                        {o.tire_count} tires{TYPE_LABEL[o.tire_type] ? ` · ${TYPE_LABEL[o.tire_type]}` : ""}
                        {o.tier ? ` · ${o.tier}` : ""} · {o.sizes.join(", ")}
                      </p>
                    </div>
                    <p className="whitespace-nowrap text-lg font-bold" data-testid="offer-price">{money(o.price_cents)}</p>
                  </li>
                ))}
              </ul>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
