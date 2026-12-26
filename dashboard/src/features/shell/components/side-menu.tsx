"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { MENU } from "@/constants/menu";
import { cn } from "@/lib/utils";
import { t } from "@/lib/i18n";

interface SideMenuProps {
  can: (permission: string | null) => boolean;
  userName: string;
  onSignOut: () => void;
}

export function SideMenu({ can, userName, onSignOut }: SideMenuProps) {
  const pathname = usePathname();
  return (
    <nav aria-label={t("shell.navigation")} className="flex flex-col gap-1 p-3">
      <p className="mb-2 hidden px-2 font-semibold md:block">{t("app.name")}</p>
      {MENU.filter((item) => can(item.permission)).map((item) => {
        const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
        return (
          <Link
            key={item.key}
            href={item.href}
            aria-current={active ? "page" : undefined}
            className={cn("flex items-center gap-2 rounded-md px-2 py-2 text-sm hover:bg-black/5", active && "bg-black/10 font-medium")}
          >
            <Icon name={item.icon} />
            {t(item.labelKey)}
          </Link>
        );
      })}
      <div className="mt-3 border-t border-border pt-3">
        <p className="px-2 pb-2 text-xs text-muted-foreground">{t("shell.signed_in_as", { name: userName })}</p>
        <Button variant="outline" size="sm" className="w-full" onClick={onSignOut}>
          <Icon name="signOut" />
          {t("shell.sign_out")}
        </Button>
      </div>
    </nav>
  );
}
