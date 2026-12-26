import { t } from "@/lib/i18n";

export function Loading() {
  return <p role="status" className="py-6 text-sm text-muted-foreground">{t("common.loading")}</p>;
}

export function EmptyState({ message }: { message: string }) {
  return <p className="rounded-md border border-dashed border-border p-6 text-center text-sm text-muted-foreground">{message}</p>;
}

export function ErrorNote({ message }: { message: string | null | undefined }) {
  if (!message) return null;
  return <p role="alert" className="text-sm text-destructive">{message}</p>;
}

/** A fetch error as returned by `apiFetcher` (an `ApiError`) or any thrown value. */
export function LoadError({ error }: { error: unknown }) {
  if (!error) return null;
  const message = (error as { message?: string }).message || t("common.load_failed");
  return <ErrorNote message={message} />;
}
