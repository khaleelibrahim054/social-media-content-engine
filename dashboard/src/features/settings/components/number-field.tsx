import { Input } from "@/components/ui/input";
import { FormField } from "@/components/shared/form-field";
import type { UseFormRegisterReturn } from "react-hook-form";

interface NumberFieldProps {
  id: string;
  label: string;
  hint?: string;
  error?: string;
  step?: string;
  registration: UseFormRegisterReturn;
}

export function NumberField({ id, label, hint, error, step, registration }: NumberFieldProps) {
  return (
    <FormField id={id} label={label} hint={hint} error={error}>
      <Input id={id} type="number" step={step ?? "1"} inputMode="decimal" aria-invalid={!!error} {...registration} />
    </FormField>
  );
}
