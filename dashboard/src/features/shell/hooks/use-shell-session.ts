"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { ROUTES } from "@/constants/routes";
import { logout } from "@/services/admin-service";
import { setCsrfToken, setUnauthorizedHandler } from "@/services/api";

/** Redirects to sign-in when any request answers 401, and offers sign-out. */
export function useShellSession() {
  const router = useRouter();

  useEffect(() => {
    setUnauthorizedHandler(() => router.replace(ROUTES.signIn));
    return () => setUnauthorizedHandler(null);
  }, [router]);

  const signOut = async () => {
    await logout();
    setCsrfToken(null);
    router.replace(ROUTES.signIn);
  };

  return { signOut };
}
