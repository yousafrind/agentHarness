"use client";
import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { toast } from "sonner";

export default function SkillsPage() {
  const [name, setName] = useState("");
  const [domain, setDomain] = useState("");
  const qc = useQueryClient();

  const { data: skills = [] } = useQuery({ queryKey: ["skills"], queryFn: api.skills.list });
  const create = useMutation({
    mutationFn: () => api.skills.create({ name, domain }),
    onSuccess: () => {
      toast.success("Skill pack generation queued");
      qc.invalidateQueries({ queryKey: ["skills"] });
      setName(""); setDomain("");
    },
    onError: (e: Error) => toast.error(e.message),
  });

  return (
    <div className="max-w-3xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold">Skill Packs</h1>
        <p className="text-muted-foreground text-sm mt-1">Domain knowledge packs injected into agent prompts.</p>
      </div>

      <div className="border rounded-lg p-6 space-y-4">
        <h2 className="font-semibold">Generate New Pack</h2>
        <div className="flex gap-3">
          <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Pack name" className="flex-1 px-3 py-2 border rounded-md text-sm" />
          <input value={domain} onChange={(e) => setDomain(e.target.value)} placeholder="Domain (e.g. finance)" className="flex-1 px-3 py-2 border rounded-md text-sm" />
          <button onClick={() => create.mutate()} disabled={!name || !domain || create.isPending} className="px-4 py-2 bg-primary text-primary-foreground rounded-md text-sm font-medium disabled:opacity-50">
            {create.isPending ? "Queuing..." : "Generate"}
          </button>
        </div>
      </div>

      <div className="border rounded-lg divide-y">
        {skills.length === 0 && <p className="p-4 text-sm text-muted-foreground">No skill packs yet.</p>}
        {skills.map((s) => (
          <div key={s.id} className="px-4 py-3">
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium text-sm">{s.name}</p>
                <p className="text-xs text-muted-foreground">{s.domain} · v{s.version}</p>
              </div>
              {s.is_public && <span className="text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded">Public</span>}
            </div>
            {s.description && <p className="text-xs text-muted-foreground mt-1">{s.description}</p>}
          </div>
        ))}
      </div>
    </div>
  );
}
