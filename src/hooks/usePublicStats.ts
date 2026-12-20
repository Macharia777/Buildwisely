import { useEffect, useState } from "react";
import { API_URL } from "@/lib/env";

export interface PublicStats {
  total_projects: number;
  completed_projects: number;
  in_progress_projects: number;
  active_clients: number;
}

type Status = "idle" | "loading" | "success" | "error";

/**
 * Pulls live platform numbers from the BuildWisely backend's public stats
 * endpoint. Falls back to `status: "error"` (no fabricated numbers) when the
 * backend at buildwise-preview isn't running.
 */
export function usePublicStats() {
  const [stats, setStats] = useState<PublicStats | null>(null);
  const [status, setStatus] = useState<Status>("idle");

  useEffect(() => {
    const controller = new AbortController();
    setStatus("loading");

    fetch(`${API_URL}/api/public/stats/`, { signal: controller.signal })
      .then((res) => {
        if (!res.ok) throw new Error(`Request failed: ${res.status}`);
        return res.json();
      })
      .then((data: PublicStats) => {
        setStats(data);
        setStatus("success");
      })
      .catch((err) => {
        if (controller.signal.aborted) return;
        console.warn("BuildWisely public stats unavailable:", err);
        setStatus("error");
      });

    return () => controller.abort();
  }, []);

  return { stats, status };
}
