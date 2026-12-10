import { Building2, Users, Loader2 } from "lucide-react";
import { useQuery } from "@tanstack/react-query";

import { useAuth } from "@/hooks/useAuth";
import { organizationService } from "@/services/organization";

export default function Organizations() {
  const { organization } = useAuth();

  const organizationId = organization?.id ?? "";

  const hasAccess =
    organization?.role === "owner" ||
    organization?.role === "admin";

  const members = useQuery({
    queryKey: ["members", organizationId],

    queryFn: () =>
      organizationService.getMembers(organizationId),

    enabled: !!organizationId && hasAccess,
  });

  if (!organization) {
    return <p>No organization selected.</p>;
  }

  return (
    <div className="space-y-8">

      <div>
        <h1 className="text-3xl font-bold">
          Organization
        </h1>

        <p className="mt-2 text-slate-400">
          Manage your workspace and view members.
        </p>
      </div>

      <section className="rounded-xl border border-slate-800 bg-[#111827] p-6">

        <div className="flex items-center gap-4">

          <div className="rounded-xl bg-indigo-500/15 p-4">
            <Building2 className="size-8 text-indigo-400" />
          </div>

          <div>
            <h2 className="text-xl font-semibold">
              {organization.name}
            </h2>

            <p className="text-sm text-slate-400">
              {organization.slug}
            </p>
          </div>

          <span className="ml-auto rounded-full bg-indigo-500/15 px-3 py-1 text-sm capitalize text-indigo-300">
            {organization.role}
          </span>

        </div>

        <div className="mt-6 border-t border-slate-800 pt-5">

          <p className="text-xs text-slate-500">
            ORGANIZATION ID
          </p>

          <p className="mt-2 break-all font-mono text-sm">
            {organization.id}
          </p>

        </div>

      </section>

      <section className="rounded-xl border border-slate-800 bg-[#111827] p-6">

        <div className="mb-6 flex items-center gap-3">
          <Users className="size-5 text-indigo-400" />

          <h2 className="text-lg font-semibold">
            Organization Members
          </h2>
        </div>

        {!hasAccess ? (
          <p className="text-slate-400">
            Owner or admin access is required.
          </p>
        ) : members.isLoading ? (
          <Loader2 className="animate-spin text-indigo-400" />
        ) : members.isError ? (
          <p className="text-red-400">
            Failed to load members.
          </p>
        ) : (
          <div className="overflow-x-auto">

            <table className="w-full text-left text-sm">

              <thead className="text-slate-400">
                <tr>
                  <th className="p-3">Name</th>
                  <th className="p-3">Email</th>
                  <th className="p-3">Role</th>
                  <th className="p-3">Status</th>
                </tr>
              </thead>

              <tbody>
                {(members.data ?? []).map((member) => (
                  <tr
                    key={member.id}
                    className="border-t border-slate-800"
                  >
                    <td className="p-3">
                      {member.full_name}
                    </td>

                    <td className="p-3 text-slate-400">
                      {member.email}
                    </td>

                    <td className="p-3 capitalize text-indigo-300">
                      {member.role}
                    </td>

                    <td className="p-3">
                      <span className={
                        member.is_active
                          ? "text-emerald-400"
                          : "text-red-400"
                      }>
                        {member.is_active ? "Active" : "Inactive"}
                      </span>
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