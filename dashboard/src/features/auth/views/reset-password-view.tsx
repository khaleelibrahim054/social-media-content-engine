"use client";

import Link from "next/link";
import { useQueryState } from "nuqs";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { FormField } from "@/components/shared/form-field";
import { ErrorNote } from "@/components/shared/state-notes";
import { useAction } from "@/components/shared/use-action";
import { LIMITS } from "@/constants/limits";
import { ROUTES } from "@/constants/routes";
import { t } from "@/lib/i18n";
import { requestReset, resetPassword } from "@/services/admin-service";

/** Two modes in one URL: no `token` → ask for a link by email; with `token` (from the link) → choose a new password. */
export function ResetPasswordView() {
  const [token] = useQueryState("token");
  const [value, setValue] = useState("");
  const [done, setDone] = useState(false);
  const action = useAction();

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    const result = await action.run(() => (token ? resetPassword(token, value) : requestReset(value.trim())));
    if (result.ok) setDone(true);
  };

  return (
    <main className="flex min-h-screen items-center justify-center p-4">
      <Card className="w-full max-w-sm">
        <CardHeader>
          <CardTitle>{token ? t("auth.reset.title_new") : t("auth.reset.title_request")}</CardTitle>
        </CardHeader>
        <CardContent>
          {done ? (
            <p role="status" className="text-sm">{token ? t("auth.reset.done_new") : t("auth.reset.done_request")}</p>
          ) : (
            <form className="flex flex-col gap-4" onSubmit={submit}>
              <FormField id="reset-value" label={token ? t("auth.reset.new_password") : t("auth.email")}>
                <Input
                  id="reset-value"
                  type={token ? "password" : "email"}
                  required
                  maxLength={token ? LIMITS.passwordMaxLength : LIMITS.emailMaxLength}
                  autoComplete={token ? "new-password" : "email"}
                  value={value}
                  onChange={(event) => setValue(event.target.value)}
                />
              </FormField>
              <ErrorNote message={action.error} />
              <Button type="submit" disabled={action.pending || !value}>{t("auth.reset.submit")}</Button>
            </form>
          )}
          <p className="mt-4 text-sm"><Link className="underline" href={ROUTES.signIn}>{t("auth.back_to_sign_in")}</Link></p>
        </CardContent>
      </Card>
    </main>
  );
}
