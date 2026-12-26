"use client";

import { useState } from "react";
import type { ApiResult } from "@/services/types";

/** Runs one mutation, tracks pending state and keeps the API's error message for display. */
export function useAction() {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = async <T,>(call: () => Promise<ApiResult<T>>): Promise<ApiResult<T>> => {
    setPending(true);
    setError(null);
    try {
      const result = await call();
      if (!result.ok) setError(result.error.message || result.error.errorKey);
      return result;
    } finally {
      setPending(false);
    }
  };

  return { run, pending, error, clearError: () => setError(null) };
}
