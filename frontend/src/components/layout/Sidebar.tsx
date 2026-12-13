import {
  Layers,
  LayoutDashboard,
  ChartNoAxesCombined,
  Activity,
  Terminal,
  KeyRound,
  Users,
  Database,
  BrainCircuit,
  Wallet,
  LogOut,
  Building2,
} from "lucide-react";

import { NavLink, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { useAuth } from "@/hooks/useAuth";

const navigation = [
  {
    name: "Overview",
    path: "/dashboard",
    icon: LayoutDashboard,
  },
  {
    name: "Analytics",
    path: "/analytics",
    icon: ChartNoAxesCombined,
  },
  {
    name: "Usage Logs",
    path: "/usage",
    icon: Activity,
  },
  {
    name: "Playground",
    path: "/playground",
    icon: Terminal,
  },
  {
    name: "Organization",
    path: "/organizations",
    icon: Building2,
  },
  {
    name: "Teams",
    path: "/teams",
    icon: Users,
  },
  {
    name: "API Keys",
    path: "/api-keys",
    icon: KeyRound,
  },
  {
    name: "Budgets",
    path: "/budgets",
    icon: Wallet,
  },
  {
    name: "Knowledge Base",
    path: "/knowledge",
    icon: Database,
  },
  {
    name: "Knowledge Assistant",
    path: "/knowledge-assistant",
    icon: BrainCircuit,
  },
];

const upcoming = [
  { name: "AI Agents", icon: BrainCircuit },
];

export default function Sidebar() {
  const {
    organization,
    organizations,
    selectOrganization,
    logout,
  } = useAuth();

  const navigate = useNavigate();

  async function handleLogout() {
    try {
      await logout();
      toast.success("Signed out successfully");
    } catch {
      toast.warning("Signed out locally. Server logout could not be confirmed.");
    } finally {
      navigate("/login", { replace: true });
    }
  }

  return (
    <aside className="w-64 min-h-full bg-[#101622] border-r border-slate-800 flex flex-col p-5">

      <div className="flex items-center gap-3 mb-8">
        <Layers className="size-8 text-indigo-400" />
        <span className="text-xl font-bold">TokenOps</span>
      </div>

      <div className="border border-slate-800 rounded-lg p-3 mb-8">

        <p className="text-xs text-slate-500 mb-2">
          WORKSPACE
        </p>

        <select
          aria-label="Select organization"
          className="w-full bg-[#101622] text-sm outline-none"
          value={organization?.id ?? ""}
          onChange={(e) => selectOrganization(e.target.value)}
        >
          {!organization && (
            <option value="">No organization</option>
          )}

          {organizations.map((org) => (
            <option key={org.id} value={org.id}>
              {org.name}
            </option>
          ))}
        </select>

        <p className="text-xs text-indigo-400 capitalize mt-2">
          {organization?.role}
        </p>

      </div>

      <p className="text-xs text-slate-500 mb-3">
        PLATFORM
      </p>

      <nav className="space-y-1">

        {navigation.map(({ name, path, icon: Icon }) => (
          <NavLink
            key={path}
            to={path}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg px-3 py-3 text-sm transition-colors ${
                isActive
                  ? "bg-indigo-500/15 text-indigo-300"
                  : "text-slate-400 hover:bg-slate-800 hover:text-white"
              }`
            }
          >
            <Icon className="size-4" />
            {name}
          </NavLink>
        ))}

      </nav>

      <p className="text-xs text-slate-500 mt-8 mb-3">
        COMING LATER
      </p>

      <div className="space-y-1">
        {upcoming.map(({ name, icon: Icon }) => (
          <div
            key={name}
            className="flex items-center gap-3 px-3 py-3 text-sm text-slate-600"
          >
            <Icon className="size-4" />
            {name}
          </div>
        ))}
      </div>

      <button
        onClick={handleLogout}
        className="mt-auto pt-8 flex items-center gap-3 px-3 text-sm text-slate-400 hover:text-red-400"
      >
        <LogOut className="size-4" />
        Logout
      </button>

    </aside>
  );
}