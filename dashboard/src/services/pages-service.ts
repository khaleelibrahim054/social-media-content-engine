import { API_ROUTES } from "./api-routes";
import { apiClient } from "./api";
import type { Asset, Page, PageWrite, PlanItem, PlanItemWrite, Slot, TestResult } from "./types";

export const listPages = () => apiClient<Page[]>(API_ROUTES.pages);
export const getPage = (id: string) => apiClient<Page>(API_ROUTES.page(id));
export const createPage = (body: PageWrite) => apiClient<Page>(API_ROUTES.pages, { method: "POST", body });
export const updatePage = (id: string, body: PageWrite) => apiClient<Page>(API_ROUTES.page(id), { method: "PUT", body });
export const deletePage = (id: string) => apiClient<{ ok: boolean }>(API_ROUTES.page(id), { method: "DELETE" });
export const listAssets = (id: string) => apiClient<Asset[]>(API_ROUTES.pageAssets(id));
export const deleteAsset = (id: string, name: string) =>
  apiClient<{ ok: boolean }>(API_ROUTES.pageAsset(id, name), { method: "DELETE" });
export const uploadAsset = (id: string, file: File) => apiClient<Asset>(API_ROUTES.pageAsset(id, file.name), { method: "PUT", file });
export const listSlots = (id: string) => apiClient<Slot[]>(API_ROUTES.pageSlots(id));
export const createSlot = (id: string, body: Omit<Slot, "id">) => apiClient<Slot>(API_ROUTES.pageSlots(id), { method: "POST", body });
export const updateSlot = (id: string, slotId: string, body: Omit<Slot, "id">) =>
  apiClient<Slot>(API_ROUTES.pageSlot(id, slotId), { method: "PUT", body });
export const deleteSlot = (id: string, slotId: string) =>
  apiClient<{ ok: boolean }>(API_ROUTES.pageSlot(id, slotId), { method: "DELETE" });
export const testInstagram = (id: string) => apiClient<TestResult>(API_ROUTES.pageTestInstagram(id), { method: "POST" });
export const testTelegram = (id: string) => apiClient<TestResult>(API_ROUTES.pageTestTelegram(id), { method: "POST" });

export const listPlan = (id: string) => apiClient<PlanItem[]>(API_ROUTES.pagePlan(id));
export const createPlanItem = (id: string, body: PlanItemWrite) => apiClient<PlanItem>(API_ROUTES.pagePlan(id), { method: "POST", body });
export const updatePlanItem = (itemId: string, body: PlanItemWrite) => apiClient<PlanItem>(API_ROUTES.planItem(itemId), { method: "PUT", body });
export const deletePlanItem = (itemId: string) => apiClient<{ ok: boolean }>(API_ROUTES.planItem(itemId), { method: "DELETE" });
export const generatePlan = (id: string) => apiClient<{ ok: boolean }>(API_ROUTES.pagePlanGenerate(id), { method: "POST" });
