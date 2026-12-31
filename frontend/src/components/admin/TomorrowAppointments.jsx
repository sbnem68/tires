import { useEffect, useState } from "react";
import { adminTomorrowAppointments } from "@/lib/deskApi";

/**
 * Tomorrow's booked appointments, for the desk's day-before check.
 *
 * This is the list the day-before reminder exists to make usable: who confirmed, who asked for another
 * time, who has not answered, and who got no reminder at all. A booking with no reminder is shown and
 * marked, because that is the driver most likely to arrive unexpected. Nothing here sends, moves or
 * cancels an appointment - it is a read, and the call is the operator's.
 */
const STATE_LABELS = {
  coming: "Confirmed",
  another_time: "Asked for another time",
  not_answered: "Not answered yet",
  no_reminder: "No reminder sent",
};

const STATE_STYLES = {
  coming: "text-emerald-700",
  another_time: "text-amber-700",
  not_answered: "text-muted-foreground",
  no_reminder: "text-red-600",
};

export default function TomorrowAppointments({ token }) {
  const [data, setData] = useState(null);
  const [problem, setProblem] = useState("");

  useEffect(() => {
    let live = true;
    setData(null);
    setProblem("");
    adminTomorrowAppointments(token)
      .then((body) => { if (live) setData(body); })
      .catch(() => {
        if (live) setProblem("We couldn’t read tomorrow’s appointments just now. Try again in a moment.");
      });
    return () => { live = false; };
  }, [token]);

  return (
    <section className="mt-3 rounded-lg border bg-background p-3 text-sm" data-testid="desk-tomorrow">
      <h2 className="font-semibold">Tomorrow’s appointments</h2>
      {problem && (
        <p className="mt-2 text-red-600" role="alert" data-testid="desk-tomorrow-problem">{problem}</p>
      )}
      {!problem && !data && (
        <p className="mt-2 text-muted-foreground">Reading tomorrow’s list…</p>
      )}
      {data && data.appointments.length === 0 && (
        <p className="mt-2 text-muted-foreground" data-testid="desk-tomorrow-empty">
          No appointments are booked for {data.date}.
        </p>
      )}
      {data && data.appointments.length > 0 && (
        <ul className="mt-2 divide-y">
          {data.appointments.map((row) => (
            <li className="py-2" key={row.quote_id} data-testid="desk-tomorrow-row">
              <p className="font-medium">
                {row.time_label} — {row.shop_name}{row.city_name ? `, ${row.city_name}` : ""}
              </p>
              <p className={STATE_STYLES[row.state] || "text-muted-foreground"} data-testid="desk-tomorrow-state">
                {STATE_LABELS[row.state] || row.state}
                {row.state === "no_reminder" && row.skip_reason_text ? ` — ${row.skip_reason_text}` : ""}
              </p>
              <p className="text-muted-foreground" data-testid="desk-tomorrow-contact">
                {row.driver_phone
                  ? `Call: ${row.driver_phone}`
                  : (row.driver_email ? `Email: ${row.driver_email}` : "No contact on file")}
              </p>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
