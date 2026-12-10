import { Navigate, Outlet } from "react-router-dom";
import { Loader2, Menu } from "lucide-react";

import Sidebar from "./Sidebar";
import { useAuth } from "@/hooks/useAuth";

import {
  Sheet,
  SheetContent,
  SheetTrigger,
  SheetTitle,
} from "@/components/ui/sheet";

export default function DashboardLayout() {
  const { user, isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen bg-[#090d16] flex items-center justify-center">
        <Loader2 className="size-8 animate-spin text-indigo-400" />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  const initials = user?.full_name
    .split(" ")
    .slice(0, 2)
    .map((name) => name[0])
    .join("")
    .toUpperCase();

  return (
    <div className="dark min-h-screen bg-[#090d16] text-white flex">

      <div className="hidden lg:flex shrink-0">
        <Sidebar />
      </div>

      <div className="flex-1 min-w-0">

        <header className="h-16 border-b border-slate-800 flex items-center justify-between px-6">

          <div className="flex items-center gap-4">

            <div className="lg:hidden">
              <Sheet>
                <SheetTrigger
                    aria-label="Open navigation"
                    className="flex items-center justify-center"
                  >
                    <Menu className="size-6" />
                  </SheetTrigger>

                <SheetContent
                  side="left"
                  className="p-0 w-64 bg-[#101622] text-white border-slate-800"
                >
                  <SheetTitle className="sr-only">
                    Navigation
                  </SheetTitle>

                  <Sidebar />
                </SheetContent>
              </Sheet>
            </div>

            <span className="text-sm text-slate-400">
              Workspace
            </span>

          </div>

          <div className="flex items-center gap-3">

            <div className="hidden sm:block text-right">
              <p className="text-sm font-medium">
                {user?.full_name}
              </p>

              <p className="text-xs text-slate-500">
                {user?.email}
              </p>
            </div>

            <div className="size-9 rounded-full bg-indigo-600/20 text-indigo-300 flex items-center justify-center text-sm">
              {initials}
            </div>

          </div>

        </header>

        <main className="p-6 lg:p-8">
          <Outlet />
        </main>

      </div>
    </div>
  );
}