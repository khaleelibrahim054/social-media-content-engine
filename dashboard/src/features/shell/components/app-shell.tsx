"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { Loading } from "@/components/shared/state-notes";
import { useMe } from "@/features/auth/hooks/use-me";
import { MENU } from "@/constants/menu";
import { ROUTES } from "@/constants/routes";
import { t } from "@/lib/i18n";
import { useShellSession } from "../hooks/use-shell-session";
import { SideMenu } from "./side-menu";

/** Guards every signed-in screen: no session → sign-in; the menu shows only what the user may open. */
export function AppShell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const { me, error, isLoading, can } = useMe();
  const [open, setOpen] = useState(false);

  const { signOut } = useShellSession();

  useEffect(() => setOpen(false), [pathname]);

  const signedOut = !isLoading && (!!error || !me);
  useEffect(() => {
    if (signedOut) router.replace(ROUTES.signIn);
  }, [signedOut, router]);

  if (isLoading || signedOut || !me) return <Loading />;
  const required = MENU.find((item) => pathname === item.href || pathname.startsWith(`${item.href}/`));
  const forbidden = required !== undefined && !can(required.permission);

  return (
    <div className="min-h-screen md:flex">
      <div className="flex items-center justify-between border-b border-border bg-card p-3 md:hidden">
        <span className="font-semibold">{t("app.name")}</span>
        <Button variant="outline" size="sm" aria-expanded={open} aria-controls="side-menu" onClick={() => setOpen(!open)}>
          <Icon name={open ? "close" : "menu"} />
          {t("shell.menu")}
        </Button>
      </div>
      <aside id="side-menu" className={`${open ? "block" : "hidden"} border-border bg-card md:block md:w-60 md:shrink-0 md:border-r`}>
        <SideMenu can={can} userName={me.user.name} onSignOut={signOut} />
      </aside>
      <main className="min-w-0 flex-1 p-3 sm:p-6">{forbidden ? <p role="alert" className="text-sm">{t("shell.forbidden")}</p> : children}</main>
    </div>
  );
}
