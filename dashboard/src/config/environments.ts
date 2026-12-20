// The only reader of process.env in src/.
export type AppEnv = "Local" | "Development" | "Testing" | "Staging" | "Production";

export interface DashboardConfig {
  appEnv: string;
  apiInternalUrl: string;
}

export const config: DashboardConfig = {
  appEnv: process.env.APP_ENV ?? "Local",
  apiInternalUrl: process.env.API_INTERNAL_URL ?? "http://localhost:8000",
};
