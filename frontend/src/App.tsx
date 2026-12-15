import {
  Routes,
  Route,
  Navigate,
} from "react-router-dom";

import { Loader2 } from "lucide-react";

import { AuthProvider } from "@/context/AuthContext";
import { useAuth } from "@/hooks/useAuth";

import DashboardLayout from "@/components/layout/DashboardLayout";

import Login from "@/pages/auth/Login";
import Register from "@/pages/auth/Register";

import Dashboard from "@/pages/Dashboard";
import Analytics from "@/pages/Analytics";
import UsageLogs from "@/pages/UsageLogs";
import Organizations from "@/pages/Organizations";
import Teams from "@/pages/Teams";
import ApiKeys from "@/pages/ApiKeys";
import Playground from "@/pages/Playground";
import Budgets from "@/pages/Budgets";
import KnowledgeBase from "@/pages/KnowledgeBase";
import KnowledgeAssistant from "@/pages/KnowledgeAssistant";
import AgentPlayground from "@/pages/AgentPlayground";
import Evaluations from "@/pages/Evaluations";

function PublicRoute({
  children,
}: {
  children: React.ReactNode;
}) {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen bg-[#090d16] flex items-center justify-center">
        <Loader2 className="size-8 text-indigo-400 animate-spin" />
      </div>
    );
  }

  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />;
  }

  return <div className="dark">{children}</div>;
}

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        {/* Public Routes */}

        <Route
          path="/login"
          element={
            <PublicRoute>
              <Login />
            </PublicRoute>
          }
        />

        <Route
          path="/register"
          element={
            <PublicRoute>
              <Register />
            </PublicRoute>
          }
        />

        {/* Protected Dashboard Routes */}

        <Route element={<DashboardLayout />}>
          <Route
            path="/dashboard"
            element={<Dashboard />}
          />

          <Route
            path="/analytics"
            element={<Analytics />}
          />

          <Route
            path="/usage"
            element={<UsageLogs />}
          />

          <Route
            path="/organizations"
            element={<Organizations />}
          />

          <Route
            path="/teams"
            element={<Teams />}
          />

          <Route
            path="/api-keys"
            element={<ApiKeys />}
          />

          <Route
            path="/playground"
            element={<Playground />}
          />

          <Route
            path="/budgets"
            element={<Budgets />}
          />

          <Route
            path="/agents"
            element={<AgentPlayground />}
          />

          <Route
            path="/knowledge"
            element={<KnowledgeBase />}
          />

          <Route
            path="/knowledge-assistant"
            element={<KnowledgeAssistant />}
          />

          <Route
            path="/evaluations"
            element={<Evaluations />}
          />
        </Route>

        {/* Default Redirect */}

        <Route
          path="/"
          element={<Navigate to="/dashboard" replace />}
        />

        {/* Unknown Route Redirect */}

        <Route
          path="*"
          element={<Navigate to="/dashboard" replace />}
        />
      </Routes>
    </AuthProvider>
  );
}