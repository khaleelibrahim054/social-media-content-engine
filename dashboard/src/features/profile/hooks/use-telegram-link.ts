"use client";

import { useState } from "react";
import { useAction } from "@/components/shared/use-action";
import { createTelegramLink } from "@/services/admin-service";

export function useTelegramLink() {
  const [link, setLink] = useState<{ code: string; expiresAt: string } | null>(null);
  const action = useAction();
  const create = async () => {
    const result = await action.run(createTelegramLink);
    if (result.ok) setLink(result.data);
  };
  return { link, create, pending: action.pending, error: action.error };
}
