"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Icon } from "@/components/ui/icon";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ROUTES } from "@/constants/routes";
import { t } from "@/lib/i18n";
import { signInSchema, type SignInValues } from "../schema";
import { useSignIn } from "../hooks/use-sign-in";

export function SignInView() {
  const router = useRouter();
  const { signIn, errorMessage } = useSignIn();
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<SignInValues>({ resolver: zodResolver(signInSchema) });

  return (
    <main className="flex min-h-screen items-center justify-center p-4">
      <Card className="w-full max-w-sm">
        <CardHeader>
          <CardTitle>{t("auth.title")}</CardTitle>
          <CardDescription>{t("app.name")}</CardDescription>
        </CardHeader>
        <CardContent>
          <form className="flex flex-col gap-4" noValidate onSubmit={handleSubmit(async (values) => {
              if (await signIn(values)) router.replace(ROUTES.overview);
            })}>
            <div className="flex flex-col gap-2">
              <Label htmlFor="email">{t("auth.email")}</Label>
              <Input id="email" type="email" autoComplete="email" aria-invalid={!!errors.email} {...register("email")} />
              {errors.email && <p role="alert" className="text-sm text-destructive">{errors.email.message}</p>}
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="password">{t("auth.password")}</Label>
              <Input id="password" type="password" autoComplete="current-password" aria-invalid={!!errors.password} {...register("password")} />
              {errors.password && <p role="alert" className="text-sm text-destructive">{errors.password.message}</p>}
            </div>
            {errorMessage && <p role="alert" className="text-sm text-destructive">{errorMessage}</p>}
            <Button type="submit" disabled={isSubmitting}>
              <Icon name="signIn" />
              {isSubmitting ? t("auth.submitting") : t("auth.submit")}
            </Button>
          </form>
          <p className="mt-4 text-sm">
            <Link className="underline" href={ROUTES.resetPassword}>{t("auth.forgot")}</Link>
          </p>
        </CardContent>
      </Card>
    </main>
  );
}
