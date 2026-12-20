/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_URL: string;
  readonly VITE_CLIENT_APP_URL: string;
  readonly VITE_ARCHITECT_APP_URL: string;
  readonly VITE_MANAGER_APP_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
