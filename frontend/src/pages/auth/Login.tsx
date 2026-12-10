import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Layers, Loader2 } from "lucide-react";
import { toast } from "sonner";

import { useAuth } from "@/hooks/useAuth";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);

  const { login } = useAuth();
  const navigate = useNavigate();

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);

    try {
      await login({ email, password });

      toast.success("Welcome to TokenOps");

      navigate("/dashboard", { replace: true });
    } catch {
      toast.error("Login failed. Check your credentials or connection.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#090d16] text-white flex items-center justify-center p-6">
      <div className="w-full max-w-md space-y-8">

        <div className="flex justify-center items-center gap-3">
          <Layers className="size-9 text-indigo-400" />
          <span className="text-3xl font-bold">TokenOps</span>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-[#111827] p-8">

          <h1 className="text-2xl font-semibold">
            Welcome back
          </h1>

          <p className="text-slate-400 mt-2 mb-8 text-sm">
            Sign in to your AI management workspace.
          </p>

          <form onSubmit={handleSubmit} className="space-y-5">

            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>

              <Input
                id="email"
                type="email"
                autoComplete="email"
                placeholder="you@company.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>

              <Input
                id="password"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>

            <Button
              type="submit"
              disabled={loading}
              className="w-full bg-indigo-600 text-white hover:bg-indigo-500"
            >
              {loading && <Loader2 className="animate-spin" />}

              {loading ? "Signing in..." : "Sign in"}
            </Button>

          </form>

          <p className="text-sm text-center text-slate-400 mt-6">
            Don't have an account?{" "}
            <Link to="/register" className="text-indigo-400">
              Create account
            </Link>
          </p>

        </div>
      </div>
    </div>
  );
}
