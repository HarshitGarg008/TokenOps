import { useKnowledgeAccess } from "@/hooks/useKnowledge";

import RAGChat from "@/components/knowledge/RAGChat";

export default function KnowledgeAssistant() {
  const { organizationId } = useKnowledgeAccess();

  if (!organizationId) {
    return (
      <div className="rounded-xl border border-slate-800 bg-[#111827] p-8 text-center">
        <h2 className="text-lg font-semibold">
          No organization selected
        </h2>

        <p className="mt-2 text-sm text-slate-400">
          Select an organization to access
          its knowledge assistant.
        </p>
      </div>
    );
  }

  return <RAGChat key={organizationId} />;
}