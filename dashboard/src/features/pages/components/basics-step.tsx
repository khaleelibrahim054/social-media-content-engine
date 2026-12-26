import type { UseFormReturn } from "react-hook-form";
import { FormField } from "@/components/shared/form-field";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { t } from "@/lib/i18n";
import type { PageFormValues } from "../schema";
import { timezoneOptions } from "../timezones";

export function BasicsStep({ form }: { form: UseFormReturn<PageFormValues> }) {
  const { register, formState: { errors } } = form;
  return (
    <>
      <FormField id="page-name" label={t("pages.name")} error={errors.name?.message}>
        <Input id="page-name" {...register("name")} />
      </FormField>
      <FormField id="page-slug" label={t("pages.slug")} hint={t("pages.slug.hint")} error={errors.slug?.message}>
        <Input id="page-slug" {...register("slug")} />
      </FormField>
      <FormField id="page-timezone" label={t("pages.timezone")} error={errors.timezone?.message}>
        <Select id="page-timezone" {...register("timezone")}>
          {timezoneOptions(form.getValues("timezone")).map((zone) => <option key={zone} value={zone}>{zone}</option>)}
        </Select>
      </FormField>
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" {...register("active")} />
        {t("pages.active")}
      </label>
    </>
  );
}
