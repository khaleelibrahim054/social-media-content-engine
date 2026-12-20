import { z } from "zod";
import { LIMITS } from "@/constants/limits";
import { t } from "@/lib/i18n";

export const signInSchema = z.object({
  email: z.string().trim().max(LIMITS.emailMaxLength).email(t("auth.email.invalid")),
  password: z.string().min(1, t("auth.password.required")).max(LIMITS.passwordMaxLength),
});

export type SignInValues = z.infer<typeof signInSchema>;
