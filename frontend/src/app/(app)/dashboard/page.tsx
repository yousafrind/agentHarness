import { createClient } from "@/lib/supabase/server";

export default async function DashboardPage() {
  const supabase = createClient();
  const { data: { user } } = await supabase.auth.getUser();

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Dashboard</h1>
        <p className="text-muted-foreground text-sm mt-1">
          Welcome back, {user?.email}
        </p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <StatCard title="Total Runs" href="/runs" />
        <StatCard title="Skill Packs" href="/skills" />
        <StatCard title="Artifacts" href="/runs" />
      </div>
      <div className="border rounded-lg p-6">
        <h2 className="font-semibold mb-2">Quick Start</h2>
        <p className="text-sm text-muted-foreground mb-4">
          Create a new agent run from the Runs page or use the API directly.
        </p>
        <a
          href="/runs"
          className="inline-flex items-center px-4 py-2 bg-primary text-primary-foreground rounded-md text-sm font-medium hover:opacity-90"
        >
          New Run →
        </a>
      </div>
    </div>
  );
}

function StatCard({ title, href }: { title: string; href: string }) {
  return (
    <a
      href={href}
      className="border rounded-lg p-4 hover:bg-muted transition-colors block"
    >
      <p className="text-sm text-muted-foreground">{title}</p>
      <p className="text-2xl font-bold mt-1">—</p>
    </a>
  );
}
