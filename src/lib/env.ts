export const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

function portal(label: string, base: string) {
  const root = base.replace(/\/+$/, "");
  return { label, signup: root + "/signup", signin: root + "/signin" };
}

export const client = portal("Client", import.meta.env.VITE_CLIENT_APP_URL || "http://localhost:5173");
export const architect = portal("Architect", import.meta.env.VITE_ARCHITECT_APP_URL || "http://localhost:5176");
export const manager = portal("Construction Manager", import.meta.env.VITE_MANAGER_APP_URL || "http://localhost:5174");
export const portals = [client, architect, manager];
