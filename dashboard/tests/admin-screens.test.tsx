import "@testing-library/jest-dom/vitest";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { SWRConfig } from "swr";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { JOB_STATUSES, JOB_STATUS_LABELS, JOB_TYPES, JOB_TYPE_LABELS, LATE_APPROVAL_POLICIES, LATE_APPROVAL_POLICY_LABELS, USER_STATUS_LABELS } from "@/constants/enums";
import { JobsTable } from "@/features/jobs/components/jobs-table";
import { RoleFormDialog } from "@/features/roles/components/role-form-dialog";
import { settingsSchema, toFormValues } from "@/features/settings/schema";
import { SettingsForm } from "@/features/settings/components/settings-form";
import { UsersView } from "@/features/users/views/users-view";
import { t } from "@/lib/i18n";
import type { Job, RuntimeSettings, Role, User } from "@/services/types";

const svc = vi.hoisted(() => ({
  listUsers: vi.fn(), listRoles: vi.fn(), inviteUser: vi.fn(),
}));
vi.mock("@/services/admin-service", async (orig) => ({ ...(await orig<object>()), ...svc }));

const job = (status: Job["status"]): Job => ({
  id: status, type: "PublishReel", payload: {}, status, runAfter: "2026-01-01T00:00:00Z", attempts: 1, maxAttempts: 3,
  lockedBy: null, lockedAt: null, lastError: "boom", dedupeKey: null, createdAt: "2026-01-01T00:00:00Z",
});

describe("jobs", () => {
  it("offers Retry only for Failed and Dead jobs and calls the handler", async () => {
    const onRetry = vi.fn();
    render(<JobsTable jobs={JOB_STATUSES.map(job)} canRetry pending={false} onRetry={onRetry} />);
    const buttons = screen.getAllByRole("button", { name: t("jobs.retry") });
    expect(buttons).toHaveLength(2);
    await userEvent.click(buttons[0]);
    expect(onRetry).toHaveBeenCalledWith(expect.objectContaining({ status: "Failed" }));
  });
});

describe("users", () => {
  const roles: Role[] = [{ id: "r1", name: "Reviewer", systemKey: "reviewer", description: "", permissions: [], userCount: 0 }];
  const created: User = { id: "u1", email: "new@example.com", name: "New", status: "Invited", roles: [], telegramLinked: false, lockedUntil: null, createdAt: "2026-01-01T00:00:00Z" };

  beforeEach(() => {
    svc.listUsers.mockResolvedValue({ ok: true, data: [] });
    svc.listRoles.mockResolvedValue({ ok: true, data: roles });
    svc.inviteUser.mockResolvedValue({ ok: true, data: { user: created, token: "tok-123", expiresAt: "2026-01-02T00:00:00Z" } });
  });

  it("shows the one-time invite link once", async () => {
    render(
      <SWRConfig value={{ provider: () => new Map(), fetcher: undefined }}>
        <UsersView />
      </SWRConfig>,
    );
    await userEvent.click(screen.getByRole("button", { name: t("users.invite") }));
    await userEvent.type(screen.getByLabelText(t("auth.email")), "new@example.com");
    await userEvent.type(screen.getByLabelText(t("users.name")), "New");
    await userEvent.click(screen.getByRole("button", { name: t("users.invite_submit") }));
    expect(await screen.findByTestId("reset-link")).toHaveTextContent("token=tok-123");
    await userEvent.click(screen.getByRole("button", { name: t("common.done") }));
    await waitFor(() => expect(screen.queryByTestId("reset-link")).not.toBeInTheDocument());
    expect(document.body.textContent).not.toContain("tok-123");
  });
});

describe("roles", () => {
  it("submits the ticked permissions", async () => {
    const onSubmit = vi.fn();
    const catalogue = [{ key: "reels:view", labelKey: "x" }, { key: "reels:approve", labelKey: "y" }];
    render(<RoleFormDialog role={null} catalogue={catalogue} pending={false} error={null} onOpenChange={vi.fn()} onSubmit={onSubmit} />);
    await userEvent.type(screen.getByLabelText(t("roles.name")), "Helper");
    await userEvent.click(within(screen.getByRole("group", { name: t("roles.permissions") })).getByLabelText(t("permission.reels.approve")));
    await userEvent.click(screen.getByRole("button", { name: t("common.save") }));
    expect(onSubmit).toHaveBeenCalledWith({ name: "Helper", description: "", permissions: ["reels:approve"] });
  });
});

describe("settings", () => {
  const settings: RuntimeSettings = {
    generateLeadHours: 24, remindBeforeHours: 6, lateApprovalPolicy: "NextFreeSlot", minPlannedAhead: 3, planWeekday: 0,
    planHorizonDays: 14, metricsIntervalHours: 6, metricsWindowDays: 30, ttsVoices: ["a"], ttsEmotions: ["calm"], scenePaddingSec: 0.3,
  };

  it("schema rejects out-of-range numbers and empty lists, accepts the defaults", () => {
    expect(settingsSchema.safeParse(toFormValues(settings)).success).toBe(true);
    expect(settingsSchema.safeParse({ ...toFormValues(settings), generateLeadHours: 0 }).success).toBe(false);
    expect(settingsSchema.safeParse({ ...toFormValues(settings), planHorizonDays: 91 }).success).toBe(false);
    expect(settingsSchema.safeParse({ ...toFormValues(settings), ttsVoices: " , " }).success).toBe(false);
  });

  it("shows the range error and does not submit", async () => {
    const onSubmit = vi.fn();
    render(<SettingsForm settings={settings} pending={false} error={null} saved={false} onSubmit={onSubmit} />);
    const field = screen.getByLabelText(t("settings.generate_lead_hours"));
    await userEvent.clear(field);
    await userEvent.type(field, "999");
    await userEvent.click(screen.getByRole("button", { name: t("common.save") }));
    expect(await screen.findByText(t("settings.error.range", { min: 1, max: 240 }))).toBeInTheDocument();
    expect(onSubmit).not.toHaveBeenCalled();
  });
});

describe("enum labels", () => {
  it("every job status, job type, user status and policy has a label that exists", () => {
    const keys = [
      ...JOB_STATUSES.map((s) => JOB_STATUS_LABELS[s]), ...JOB_TYPES.map((s) => JOB_TYPE_LABELS[s]),
      ...Object.values(USER_STATUS_LABELS), ...LATE_APPROVAL_POLICIES.map((p) => LATE_APPROVAL_POLICY_LABELS[p]),
    ];
    for (const key of keys) expect(t(key), key).not.toBe(key);
  });
});
