"use client";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { PageHeader } from "@/components/shared/page-header";
import { ErrorNote, Loading } from "@/components/shared/state-notes";
import { useMe } from "@/features/auth/hooks/use-me";
import { formatDateTime } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useTelegramLink } from "../hooks/use-telegram-link";

export function ProfileView() {
  const { me } = useMe();
  const telegram = useTelegramLink();
  if (!me) return <Loading />;
  const { user } = me;

  return (
    <>
      <PageHeader title={t("profile.title")} />
      <div className="grid max-w-3xl gap-4">
        <Card>
          <CardHeader><CardTitle>{user.name}</CardTitle></CardHeader>
          <CardContent className="flex flex-col gap-1 text-sm">
            <p>{user.email}</p>
            <p>{t("profile.roles")}: {user.roles.map((r) => r.name).join(", ") || "—"}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>{t("profile.telegram.title")}</CardTitle></CardHeader>
          <CardContent className="flex flex-col gap-3 text-sm">
            <p>
              <Badge tone={user.telegramLinked ? "success" : "muted"}>
                {user.telegramLinked ? t("profile.telegram.linked") : t("profile.telegram.not_linked")}
              </Badge>
            </p>
            <p>{t("profile.telegram.help")}</p>
            <Button className="self-start" disabled={telegram.pending} onClick={telegram.create}>{t("profile.telegram.create")}</Button>
            <ErrorNote message={telegram.error} />
            {telegram.link ? (
              <div role="status" className="rounded-md border border-border p-3">
                <code className="text-base font-semibold">/link {telegram.link.code}</code>
                <p className="mt-1 text-xs text-muted-foreground">{t("profile.telegram.expires", { at: formatDateTime(telegram.link.expiresAt) })}</p>
              </div>
            ) : null}
          </CardContent>
        </Card>
      </div>
    </>
  );
}
