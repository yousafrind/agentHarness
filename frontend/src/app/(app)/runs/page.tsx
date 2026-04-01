import { RunPromptForm } from "@/components/agent/RunPromptForm";

export default function RunsPage() {
  return (
    <div className="max-w-2xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold">Runs</h1>
        <p className="text-muted-foreground text-sm mt-1">Create a new agent run or view past runs.</p>
      </div>
      <div className="border rounded-lg p-6">
        <h2 className="font-semibold mb-4">New Run</h2>
        <RunPromptForm />
      </div>
    </div>
  );
}
