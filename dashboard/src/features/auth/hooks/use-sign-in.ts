"use client";

import { useState } from "react";
import { login, type LoginInput } from "@/services/auth-service";
import { setCsrfToken } from "@/services/api";

export function useSignIn() {
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const signIn = async (input: LoginInput): Promise<boolean> => {
    setErrorMessage(null);
    const result = await login(input);
    if (result.ok) {
      setCsrfToken(result.data.csrfToken ?? null);
      return true;
    }
    setErrorMessage(result.error.message || null);
    return false;
  };

  return { signIn, errorMessage };
}
