import { NavLink } from "react-router-dom";
import { readAdminSession } from "@/lib/adminSession";

// The day in order: the desk first, then the requests themselves, then the prices, then the shops those
// prices belong to, then the shops not yet in, then what nobody is selling - and last, who is allowed
// to do any of it. Kept deliberately short: an admin nav that grows is a product that has not decided
// what it is for.
const LINKS = [
  { to: "/admin/desk", label: "Today" },
  { to: "/admin/pipeline", label: "Pipeline" },
  { to: "/admin/leads", label: "Requests" },
  { to: "/admin/offers", label: "Offers" },
  { to: "/admin/referrals", label: "Referrals" },
  { to: "/admin/shops", label: "Shops" },
  { to: "/admin/prospects", label: "Shops to call" },
  { to: "/admin/missed-demand", label: "Missed demand" },
  { to: "/admin/locations", label: "Locations" },
  { to: "/admin/accounts", label: "Accounts", ownerOnly: true },
  { to: "/admin/settings", label: "Email", ownerOnly: true },
];

export default function AdminNav() {
  // Accounts is the owner's screen. An operator still has the other five, and does not spend a click
  // finding out that the sixth is not theirs.
  const role = readAdminSession()?.role;
  const links = LINKS.filter((link) => !link.ownerOnly || role === "owner");
  return (
    <nav aria-label="Operator" className="mb-6 flex flex-wrap gap-2 text-sm">
      {links.map((link) => (
        <NavLink
          key={link.to}
          to={link.to}
          className={({ isActive }) =>
            `rounded-full border px-3 py-1.5 ${isActive
              ? "border-foreground bg-foreground text-background"
              : "border-muted text-muted-foreground hover:border-foreground hover:text-foreground"}`}
        >
          {link.label}
        </NavLink>
      ))}
    </nav>
  );
}
