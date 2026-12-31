import React, { useState } from "react";
import { adminEraseDriver, adminPreviewErasure } from "../../lib/ownerApi";

const failure = (error) => error?.response?.data?.detail || "That did not work. Nothing was changed.";

// The Privacy page promises deletion on request. This is where the owner does it: look first, then
// type DELETE. Money records stay, without the person's details.
export default function DriverDataPanel({ token }) {
  const [value, setValue] = useState("");
  const [found, setFound] = useState(null);
  const [confirm, setConfirm] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  const who = value.includes("@") ? { email: value.trim() } : { phone: value.trim() };

  const run = async (action) => {
    setBusy(true);
    setNotice("");
    try {
      await action();
    } catch (error) {
      setNotice(failure(error));
    } finally {
      setBusy(false);
    }
  };

  const look = (event) => {
    event.preventDefault();
    run(async () => {
      setConfirm("");
      setFound(null);
      setFound(await adminPreviewErasure(token, who));
    });
  };

  const erase = () =>
    run(async () => {
      const done = await adminEraseDriver(token, who);
      setFound(null);
      setValue("");
      setConfirm("");
      setNotice(
        `Deleted. ${done.requests} request(s), ${done.waitlist_entries} waitlist entry(ies) and `
        + `${done.email_subscriptions} email subscription(s). Not covered: ${done.not_covered.join(", ")}.`,
      );
    });

  const total = found ? found.requests.length + found.waitlist_entries + found.email_subscriptions : 0;
  const blocked = found?.blocked_by_booking?.length > 0;

  return (
    <section className="mt-6 rounded-2xl border bg-card p-4" aria-labelledby="driver-data-title">
      <h2 id="driver-data-title" className="text-base font-semibold">Delete a driver&rsquo;s data</h2>
      <p className="mt-1 text-sm text-muted-foreground">
        For a driver who asks. Name, contact details, location and messages are removed. Quotes,
        installs and fees stay without the person. This cannot be undone.
      </p>
      <form onSubmit={look} className="mt-3 flex flex-wrap items-end gap-2">
        <label className="text-sm font-medium">
          Driver email or phone
          <input
            value={value}
            onChange={(event) => { setValue(event.target.value); setFound(null); setNotice(""); }}
            className="t4t-focus mt-1 block w-72 max-w-full rounded-lg border bg-background px-3 py-2 font-normal"
          />
        </label>
        <button type="submit" disabled={busy || !value.trim()} className="t4t-focus rounded-lg border px-3 py-2 text-sm font-medium disabled:opacity-50">
          Find
        </button>
      </form>

      {found && (
        <div className="mt-3 text-sm">
          {total === 0 ? (
            <p>Nothing is stored for that address or number.</p>
          ) : (
            <>
              <p>
                Found {found.requests.length} request(s), {found.waitlist_entries} waitlist entry(ies) and{" "}
                {found.email_subscriptions} email subscription(s).
              </p>
              <ul className="mt-1 list-disc pl-5 text-muted-foreground">
                {found.requests.map((r) => <li key={r.reference}>{r.reference} &middot; {r.status}</li>)}
              </ul>
              {blocked ? (
                <p className="mt-2 font-medium text-destructive" role="alert">
                  {found.blocked_by_booking.join(", ")} is still booked. Tell the shop, then record the
                  visit or close the request before deleting.
                </p>
              ) : (
                <div className="mt-3 flex flex-wrap items-end gap-2">
                  <label className="font-medium">
                    Type DELETE to confirm
                    <input
                      value={confirm}
                      onChange={(event) => setConfirm(event.target.value)}
                      className="t4t-focus mt-1 block w-48 rounded-lg border bg-background px-3 py-2 font-normal"
                    />
                  </label>
                  <button
                    type="button"
                    onClick={erase}
                    disabled={busy || confirm !== "DELETE"}
                    className="t4t-focus rounded-lg border border-destructive px-3 py-2 font-medium text-destructive disabled:opacity-50"
                  >
                    Delete permanently
                  </button>
                </div>
              )}
            </>
          )}
        </div>
      )}
      {notice && <p className="mt-3 text-sm font-medium" role="status">{notice}</p>}
    </section>
  );
}
