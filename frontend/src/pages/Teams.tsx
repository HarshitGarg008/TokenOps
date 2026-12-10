import { useState, type FormEvent } from "react";

import {
  useQuery,
  useMutation,
  useQueryClient,
} from "@tanstack/react-query";

import { Users, Plus, Loader2 } from "lucide-react";
import { toast } from "sonner";
import axios from "axios";

import { useAuth } from "@/hooks/useAuth";
import { organizationService } from "@/services/organization";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

function TeamManagement({
  organizationId,
}: {
  organizationId: string;
}) {
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");

  const queryClient = useQueryClient();

  const teams = useQuery({
    queryKey: ["teams", organizationId],

    queryFn: () =>
      organizationService.getTeams(organizationId),
  });

  const createTeam = useMutation({
    mutationFn: () =>
      organizationService.createTeam(organizationId, {
        name: name.trim(),
        description: description.trim() || null,
      }),

    onSuccess: () => {
      toast.success("Team created successfully");

      setName("");
      setDescription("");
      setShowForm(false);

      void queryClient.invalidateQueries({
        queryKey: ["teams", organizationId],
      });
    },

    onError: (error) => {
      const detail = axios.isAxiosError(error)
        ? error.response?.data?.detail
        : null;

      toast.error(
        typeof detail === "string"
          ? detail
          : "Failed to create team"
      );
    },
  });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (name.trim().length < 2) {
      toast.error("Team name must contain at least 2 characters");
      return;
    }

    createTeam.mutate();
  }

  return (
    <div className="space-y-8">

      <div className="flex flex-wrap items-center justify-between gap-4">

        <div>
          <h1 className="text-3xl font-bold">Teams</h1>

          <p className="mt-2 text-slate-400">
            Organize AI usage by department or project.
          </p>
        </div>

        <Button
          onClick={() => setShowForm(!showForm)}
          className="bg-indigo-600 text-white hover:bg-indigo-500"
        >
          <Plus className="size-4" />
          Create Team
        </Button>

      </div>

      {showForm && (
        <form
          onSubmit={handleSubmit}
          className="max-w-xl space-y-5 rounded-xl border border-slate-800 bg-[#111827] p-6"
        >

          <h2 className="text-lg font-semibold">
            Create a new team
          </h2>

          <div className="space-y-2">
            <Label htmlFor="team-name">Team name</Label>

            <Input
              id="team-name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Engineering"
              minLength={2}
              maxLength={150}
              required
            />
          </div>

          <div className="space-y-2">

            <Label htmlFor="team-description">
              Description
            </Label>

            <textarea
              id="team-description"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              maxLength={500}
              rows={3}
              placeholder="Backend and infrastructure team"
              className="w-full rounded-lg border border-slate-700 bg-[#090d16] p-3 text-sm"
            />

          </div>

          <div className="flex gap-3">

            <Button
              type="submit"
              disabled={createTeam.isPending}
              className="bg-indigo-600 text-white"
            >
              {createTeam.isPending && (
                <Loader2 className="animate-spin" />
              )}

              Create Team
            </Button>

            <Button
              type="button"
              variant="outline"
              disabled={createTeam.isPending}
              onClick={() => setShowForm(false)}
            >
              Cancel
            </Button>

          </div>

        </form>
      )}

      {teams.isLoading ? (
        <Loader2 className="animate-spin text-indigo-400" />
      ) : teams.isError ? (
        <p className="text-red-400">Failed to load teams.</p>
      ) : teams.data?.length === 0 ? (
        <div className="rounded-xl border border-slate-800 bg-[#111827] p-12 text-center text-slate-400">
          <Users className="mx-auto mb-4 size-10" />
          No teams yet. Create your first team.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">

          {(teams.data ?? []).map((team) => (
            <div
              key={team.id}
              className="rounded-xl border border-slate-800 bg-[#111827] p-6"
            >

              <div className="flex items-center justify-between">

                <Users className="size-7 text-indigo-400" />

                <span className="text-xs text-emerald-400">
                  {team.is_active ? "Active" : "Inactive"}
                </span>

              </div>

              <h2 className="mt-5 text-lg font-semibold">
                {team.name}
              </h2>

              <p className="mt-2 text-sm text-slate-400">
                {team.description || "No description"}
              </p>

              <p className="mt-5 text-xs text-slate-500">
                Created {new Date(team.created_at).toLocaleDateString()}
              </p>

            </div>
          ))}

        </div>
      )}

    </div>
  );
}

export default function Teams() {
  const { organization } = useAuth();

  if (
    !organization ||
    !["owner", "admin"].includes(organization.role)
  ) {
    return (
      <p className="text-slate-400">
        Organization owner or admin access is required.
      </p>
    );
  }

  return (
    <TeamManagement
      key={organization.id}
      organizationId={organization.id}
    />
  );
}