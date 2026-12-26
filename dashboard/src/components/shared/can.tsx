"use client";

import { useMe } from "@/features/auth/hooks/use-me";

/** Renders its children only when the signed-in user holds the permission. */
export function Can({ permission, children }: { permission: string; children: React.ReactNode }) {
  const { can } = useMe();
  return can(permission) ? <>{children}</> : null;
}
