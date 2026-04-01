import { createClient } from "@/lib/supabase/server";

export default async function SettingsPage() {
  const supabase = createClient();
  const { data: { user } } = await supabase.auth.getUser();

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <h1 className="text-2xl font-bold">Settings</h1>
      <div className="border rounded-lg p-6 space-y-3">
        <h2 className="font-semibold">Account</h2>
        <div className="text-sm">
          <span className="text-muted-foreground">Email: </span>
          <span>{user?.email}</span>
        </div>
        <div className="text-sm">
          <span className="text-muted-foreground">User ID: </span>
          <span className="font-mono text-xs">{user?.id}</span>
        </div>
      </div>
    </div>
  );
}
