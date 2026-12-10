import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Layers, Loader2 } from "lucide-react";
import { toast } from "sonner";

import { useAuth } from "@/hooks/useAuth";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

import axios from "axios";

export default function Register() {
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    organization_name: "",
  });

  const [loading, setLoading] = useState(false);

  const { register } = useAuth();
  const navigate = useNavigate();

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
  event.preventDefault();
  setLoading(true);

  try {
    await register(form);

    toast.success("Workspace created successfully");

    navigate("/dashboard", { replace: true });

  } catch (error) {
    if (axios.isAxiosError(error)) {
      const detail = error.response?.data?.detail;

      console.error("Registration status:", error.response?.status);

      toast.error(
        typeof detail === "string"
          ? detail
          : Array.isArray(detail)
            ? detail.map((item) => item.msg).join(", ")
            : error.message
      );
    } else {
      console.error(error);
      toast.error("Registration failed");
    }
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
            Create your workspace
          </h1>

          <p className="text-slate-400 text-sm mt-2 mb-8">
            Start managing your organization's AI infrastructure.
          </p>

          <form onSubmit={handleSubmit} className="space-y-5">

            {([
              ["full_name", "Full name", "text"],
              ["email", "Email address", "email"],
              ["organization_name", "Organization name", "text"],
              ["password", "Password", "password"],
            ] as const).map(([key, label, type]) => (

              <div key={key} className="space-y-2">

                <Label htmlFor={key}>{label}</Label>

                <Input
                  id={key}
                  type={type}
                  value={form[key]}
                  minLength={
                    key === "password"
                      ? 12
                      : key === "email" ? undefined : 2
                  }
                  maxLength={
                    key === "password"
                      ? 128
                      : key === "email" ? 254 : 150
                  }
                  onChange={(e) =>
                    setForm({
                      ...form,
                      [key]: e.target.value,
                    })
                  }
                  required
                />

              </div>
            ))}

            <p className="text-xs text-slate-400">
              Password must contain at least 12 characters.
            </p>

            <Button
              type="submit"
              disabled={loading}
              className="w-full bg-indigo-600 text-white hover:bg-indigo-500"
            >
              {loading && <Loader2 className="animate-spin" />}

              {loading ? "Creating workspace..." : "Create account"}
            </Button>

          </form>

          <p className="text-sm text-center text-slate-400 mt-6">
            Already have an account?{" "}
            <Link to="/login" className="text-indigo-400">
              Sign in
            </Link>
          </p>

        </div>
      </div>
    </div>
  );
}