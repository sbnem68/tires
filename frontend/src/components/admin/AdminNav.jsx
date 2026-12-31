import { NavLink } from "react-router-dom";
import { readAdminSession } from "@/lib/adminSession";

// Grouped into the three natural rhythms of running Tires4Today so 11 screens read cleanly on a single
// compact bar without wrapping awkwardly onto an orphan line:
//   1. Daily ops: Today, Pipeline, Requests, Offers, Referrals
//   2. Supply:    Shops, Shops to call, Missed demand, Locations
//   3. System:    Accounts, Email (owner-only)
const GROUPS = [
  {
    key: "daily",
    label: "Daily",
    links: [
      { to: "/admin/desk", label: "Today" },
      { to: "/admin/pipeline", label: "Pipeline" },
      { to: "/admin/channels", label: "Channels" },
      { to: "/admin/leads", label: "Requests" },
      { to: "/admin/offers", label: "Offers" },
      { to: "/admin/referrals", label: "Referrals" },
    ],
  },
  {
    key: "supply",
    label: "Supply",
    links: [
      { to: "/admin/shops", label: "Shops" },
      { to: "/admin/prospects", label: "Shops to call" },
      { to: "/admin/missed-demand", label: "Missed demand" },
      { to: "/admin/locations", label: "Locations" },
    ],
  },
  {
    key: "system",
    label: "System",
    links: [
      { to: "/admin/accounts", label: "Accounts", ownerOnly: true },
      { to: "/admin/settings", label: "Email", ownerOnly: true },
    ],
  },
];

export default function AdminNav() {
  const role = readAdminSession()?.role;
  const visibleGroups = GROUPS.map((group) => ({
    ...group,
    links: group.links.filter((link) => !link.ownerOnly || role === "owner"),
  })).filter((group) => group.links.length > 0);

  return (
    <nav
      aria-label="Operator"
      className="mb-5 flex items-center gap-1.5 overflow-x-auto rounded-xl border bg-muted/25 px-2 py-1.5 text-xs sm:text-[13px]"
      data-testid="admin-nav"
    >
      {visibleGroups.map((group, groupIndex) => (
        <div key={group.key} className="flex shrink-0 items-center gap-1">
          {groupIndex > 0 && (
            <span
              aria-hidden="true"
              className="mx-1 h-4 w-px shrink-0 bg-border"
            />
          )}
          <span className="hidden select-none pr-1 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground/70 xl:inline">
            {group.label}
          </span>
          {group.links.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              className={({ isActive }) =>
                `t4t-focus whitespace-nowrap rounded-lg px-2.5 py-1.5 font-medium transition-colors ${
                  isActive
                    ? "bg-foreground text-background shadow-xs"
                    : "text-muted-foreground hover:bg-background hover:text-foreground"
                }`
              }
            >
              {link.label}
            </NavLink>
          ))}
        </div>
      ))}
    </nav>
  );
}
