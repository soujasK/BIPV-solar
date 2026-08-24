import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  Globe2,
  SunMedium,
  ListOrdered,
  SlidersHorizontal,
  Wallet,
  BookOpenText,
  Sun,
} from "lucide-react";
import clsx from "clsx";
import CitySelector from "./CitySelector";

const NAV_ITEMS = [
  { to: "/", label: "3D City Explorer", icon: Globe2, end: true },
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/solar-potential", label: "Solar Potential", icon: SunMedium },
  { to: "/rankings", label: "Rankings", icon: ListOrdered },
  { to: "/scenarios", label: "Scenario Simulator", icon: SlidersHorizontal },
  { to: "/optimization", label: "Optimization", icon: Wallet },
  { to: "/methodology", label: "Methodology", icon: BookOpenText },
];

export default function Sidebar() {
  return (
    <aside className="flex h-full w-[232px] shrink-0 flex-col border-r border-white/8 bg-panel">
      <div className="flex items-center gap-2.5 px-5 py-5">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand/15 text-brand">
          <Sun size={18} strokeWidth={2.25} />
        </div>
        <div>
          <div className="text-[14.5px] font-semibold tracking-tight text-text-primary">
            SolarCity <span className="text-brand">3D</span>
          </div>
          <div className="text-[11.5px] leading-none text-text-muted">BIPV Intelligence Platform</div>
        </div>
      </div>

      <CitySelector />

      <nav className="mt-3 flex-1 space-y-0.5 px-3">
        {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) =>
              clsx(
                "relative flex items-center gap-2.5 rounded-lg px-3 py-2 text-[14px] font-medium transition-colors",
                "before:absolute before:-left-3 before:top-1/2 before:h-[60%] before:w-[3px] before:-translate-y-1/2 before:rounded-r-full before:transition-opacity",
                isActive
                  ? "bg-brand/12 text-brand before:bg-brand before:opacity-100"
                  : "text-text-secondary before:opacity-0 hover:bg-white/5 hover:text-text-primary"
              )
            }
          >
            <Icon size={16.5} strokeWidth={2} />
            {label}
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-white/8 px-5 py-4">
        <div className="text-[11.5px] leading-relaxed text-text-muted">
          Prasunethon 2.0 &middot; Sustainability &amp; Climate Tech
          <br />
          Demo dataset &middot; see Methodology
        </div>
      </div>
    </aside>
  );
}
