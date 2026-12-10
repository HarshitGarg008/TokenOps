import { useState, type FormEvent } from "react";

import {
  useQuery,
  useMutation,
  useQueryClient,
} from "@tanstack/react-query";

import {
  KeyRound,
  Plus,
  Copy,
  Loader2,
  ShieldAlert,
} from "lucide-react";

import { toast } from "sonner";
import axios from "axios";

import { useAuth } from "@/hooks/useAuth";
import { organizationService } from "@/services/organization";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

function APIKeyManagement({
  organizationId,
}: {
  organizationId: string;
}) {
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [teamId, setTeamId] = useState("");

  const [generatedKey, setGeneratedKey] =
    useState<string | null>(null);

  const queryClient = useQueryClient();

  const keys = useQuery({
    queryKey: ["api-keys", organizationId],

    queryFn: () =>
      organizationService.getAPIKeys(organizationId),
  });

  const teams = useQuery({
    queryKey: ["teams", organizationId],

    queryFn: () =>
      organizationService.getTeams(organizationId),
  });

  const createKey = useMutation({
    mutationFn: async () => {
      const result = await organizationService.createAPIKey(
        organizationId,
        {
          name: name.trim(),
          team_id: teamId || null,
        }
      );

      // Keep the secret out of the mutation result cache.
      setGeneratedKey(result.api_key);
    },

    onSuccess: () => {
      setName("");
      setTeamId("");
      setShowForm(false);

      toast.success("API key generated successfully");

      void queryClient.invalidateQueries({
        queryKey: ["api-keys", organizationId],
      });
    },

    onError: (error) => {
      const detail = axios.isAxiosError(error)
        ? error.response?.data?.detail
        : null;

      toast.error(
        typeof detail === "string"
          ? detail
          : "Failed to generate API key"
      );
    },
  });

  const revokeKey = useMutation({
    mutationFn: (keyId: string) =>
      organizationService.revokeAPIKey(
        organizationId,
        keyId
      ),

    onSuccess: () => {
      setGeneratedKey(null);

      toast.success("API key revoked successfully");

      void queryClient.invalidateQueries({
        queryKey: ["api-keys", organizationId],
      });
    },

    onError: () => {
      toast.error("Failed to revoke API key");
    },
  });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (name.trim().length < 2) {
      toast.error("Key name must contain at least 2 characters");
      return;
    }

    createKey.mutate();
  }

  async function copyKey() {
    if (!generatedKey) return;

    try {
      await navigator.clipboard.writeText(generatedKey);

      toast.success("API key copied to clipboard");
    } catch {
      toast.error("Could not copy key. Copy it manually.");
    }
  }

  function handleRevoke(keyId: string, keyName: string) {
    const confirmed = window.confirm(
      `Revoke "${keyName}"? Applications using this key will lose gateway access.`
    );

    if (confirmed) {
      revokeKey.mutate(keyId);
    }
  }

  return (
    <div className="space-y-8">

      <div className="flex flex-wrap items-center justify-between gap-4">

        <div>
          <h1 className="text-3xl font-bold">API Keys</h1>

          <p className="mt-2 text-slate-400">
            Manage secure access to your LLM gateway.
          </p>
        </div>

        <Button
          disabled={createKey.isPending || !!generatedKey}
          onClick={() => setShowForm(!showForm)}
          className="bg-indigo-600 text-white hover:bg-indigo-500"
        >
          <Plus className="size-4" />
          Generate Key
        </Button>

      </div>

      {showForm && (
        <form
          onSubmit={handleSubmit}
          className="max-w-xl space-y-5 rounded-xl border border-slate-800 bg-[#111827] p-6"
        >

          <h2 className="text-lg font-semibold">
            Generate API Key
          </h2>

          <div className="space-y-2">

            <Label htmlFor="key-name">Key name</Label>

            <Input
              id="key-name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Development API Key"
              minLength={2}
              maxLength={150}
              required
            />

          </div>

          <div className="space-y-2">

            <Label htmlFor="team">Scope</Label>

            <select
              id="team"
              value={teamId}
              onChange={(e) => setTeamId(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-[#090d16] p-3 text-sm"
            >

              <option value="">
                Organization-level key
              </option>

              {(teams.data ?? []).map((team) => (
                <option key={team.id} value={team.id}>
                  {team.name}
                </option>
              ))}

            </select>

            {teams.isError && (
              <p className="text-xs text-red-400">
                Teams could not be loaded.
              </p>
            )}

          </div>

          <div className="flex gap-3">

            <Button
              type="submit"
              disabled={createKey.isPending}
              className="bg-indigo-600 text-white"
            >
              {createKey.isPending && (
                <Loader2 className="animate-spin" />
              )}

              Generate Key
            </Button>

            <Button
              type="button"
              variant="outline"
              disabled={createKey.isPending}
              onClick={() => setShowForm(false)}
            >
              Cancel
            </Button>

          </div>

        </form>
      )}

      {generatedKey && (
        <section className="space-y-5 rounded-xl border border-amber-800 bg-[#111827] p-6">

          <div className="flex items-center gap-3">
            <ShieldAlert className="size-6 text-amber-400" />

            <h2 className="text-lg font-semibold">
              Your new API key
            </h2>
          </div>

          <p className="text-sm text-amber-400">
            Copy and store this key securely.
            It will not be displayed again.
          </p>

          <div className="flex flex-wrap gap-3">

            <Input
              readOnly
              aria-label="Generated API key"
              value={generatedKey}
              className="flex-1 font-mono"
            />

            <Button variant="outline" onClick={copyKey}>
              <Copy className="size-4" />
              Copy
            </Button>

          </div>

          <Button
            onClick={() => setGeneratedKey(null)}
            className="bg-indigo-600 text-white"
          >
            Done
          </Button>

        </section>
      )}

      <section className="overflow-hidden rounded-xl border border-slate-800 bg-[#111827]">

        {keys.isLoading ? (
          <div className="flex justify-center p-12">
            <Loader2 className="animate-spin text-indigo-400" />
          </div>
        ) : keys.isError ? (
          <p className="p-8 text-red-400">
            Failed to load API keys.
          </p>
        ) : keys.data?.length === 0 ? (
          <div className="p-12 text-center text-slate-400">
            <KeyRound className="mx-auto mb-4 size-10" />
            No API keys yet. Generate your first key.
          </div>
        ) : (
          <div className="overflow-x-auto">

            <table className="w-full text-left text-sm">

              <thead className="bg-slate-900 text-slate-400">

                <tr>
                  {[
                    "Name",
                    "Key",
                    "Scope",
                    "Created",
                    "Status",
                    "Actions",
                  ].map((heading) => (
                    <th
                      key={heading}
                      className="whitespace-nowrap p-4"
                    >
                      {heading}
                    </th>
                  ))}
                </tr>

              </thead>

              <tbody>

                {(keys.data ?? []).map((key) => (
                  <tr
                    key={key.id}
                    className="border-t border-slate-800"
                  >

                    <td className="p-4">{key.name}</td>

                    <td className="whitespace-nowrap p-4 font-mono text-xs">
                      {key.key_prefix}••••••••
                    </td>

                    <td className="p-4 text-slate-400">
                      {key.team_id
                        ? teams.data?.find(
                            (team) => team.id === key.team_id
                          )?.name ?? "Team"
                        : "Organization"}
                    </td>

                    <td className="whitespace-nowrap p-4 text-slate-400">
                      {new Date(key.created_at).toLocaleDateString()}
                    </td>

                    <td className="p-4">

                      <span className={`rounded-full px-3 py-1 text-xs ${
                        key.is_active
                          ? "bg-emerald-500/10 text-emerald-400"
                          : "bg-red-500/10 text-red-400"
                      }`}>
                        {key.is_active ? "Active" : "Revoked"}
                      </span>

                    </td>

                    <td className="p-4">

                      {key.is_active ? (
                        <Button
                          variant="outline"
                          disabled={revokeKey.isPending}
                          onClick={() =>
                            handleRevoke(key.id, key.name)
                          }
                          className="text-red-400"
                        >
                          Revoke
                        </Button>
                      ) : (
                        <span className="text-slate-500">—</span>
                      )}

                    </td>

                  </tr>
                ))}

              </tbody>

            </table>

          </div>
        )}

      </section>

    </div>
  );
}

export default function ApiKeys() {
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
    <APIKeyManagement
      key={organization.id}
      organizationId={organization.id}
    />
  );
}