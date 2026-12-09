import { NavLink } from "react-router-dom";

// Five screens, in the order a day happens: the desk first, then the requests themselves, then the
// prices, then the shops those prices belong to, then the list of shops not yet in. Kept deliberately
// short - an admin nav that grows is a product that has not decided what it is for.
const LINKS = [
  { to: "/admin/desk", label: "Today" },
  { to: "/admin/leads", label: "Requests" },
  { to: "/admin/offers", label: "Offers" },
  { to: "/admin/shops", label: "Shops" },
  { to: "/admin/prospects", label: "Shops to call" },
];

export default function AdminNav() {
  return (
    <nav aria-label="Operator" className="mb-6 flex flex-wrap gap-2 text-sm">
      {LINKS.map((link) => (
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
