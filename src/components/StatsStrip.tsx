import { usePublicStats } from "@/hooks/usePublicStats";

const FALLBACK_LABEL = "—";

export function StatsStrip() {
  const { stats, status } = usePublicStats();

  const items = [
    { label: "Projects on BuildWisely", value: stats?.total_projects },
    { label: "Currently in progress", value: stats?.in_progress_projects },
    { label: "Completed builds", value: stats?.completed_projects },
    { label: "Clients served", value: stats?.active_clients },
  ];

  return (
    <div className="border-y border-border">
      <div className="container grid grid-cols-2 gap-10 py-16 md:grid-cols-4 md:py-20">
        {items.map((item) => (
          <div key={item.label}>
            <p className="text-4xl text-foreground md:text-5xl">
              {status === "success" ? item.value ?? FALLBACK_LABEL : FALLBACK_LABEL}
            </p>
            <p className="mt-2 text-xs tracking-[0.18em] text-muted-foreground">
              {item.label}
            </p>
          </div>
        ))}
      </div>
      {status === "error" && (
        <p className="pb-10 text-center text-[11px] text-muted-foreground">
          Live numbers appear once the BuildWisely platform is running.
        </p>
      )}
    </div>
  );
}
