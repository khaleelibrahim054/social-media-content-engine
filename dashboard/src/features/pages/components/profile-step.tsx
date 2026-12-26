import type { UseFormReturn } from "react-hook-form";
import { FormField } from "@/components/shared/form-field";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { LIMITS } from "@/constants/limits";
import { t } from "@/lib/i18n";
import type { PageFormValues } from "../schema";

const TEXT_FIELDS = ["about", "audience", "tone", "cta"] as const;

export function ProfileStep({ form }: { form: UseFormReturn<PageFormValues> }) {
  const { register, formState: { errors } } = form;
  return (
    <>
      {TEXT_FIELDS.map((field) => (
        <FormField key={field} id={`page-${field}`} label={t(`pages.${field}`)} error={errors[field]?.message}>
          <Textarea id={`page-${field}`} {...register(field)} />
        </FormField>
      ))}
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" {...register("allowManglishWords")} />
        {t("pages.manglish")}
      </label>
      <FormField id="page-pillars" label={t("pages.pillars")} hint={t("pages.lines.hint")}>
        <Textarea id="page-pillars" {...register("contentPillars")} />
      </FormField>
      <FormField id="page-donot" label={t("pages.do_not")} hint={t("pages.lines.hint")}>
        <Textarea id="page-donot" {...register("doNot")} />
      </FormField>
      <FormField id="page-hashtags" label={t("pages.hashtags")} hint={t("pages.hashtags.hint", { max: LIMITS.hashtagMaxCount })} error={errors.hashtagsBase?.message}>
        <Textarea id="page-hashtags" {...register("hashtagsBase")} />
      </FormField>
      <div className="grid grid-cols-2 gap-3">
        <FormField id="page-length-min" label={t("pages.length_min")} error={errors.lengthMin?.message}>
          <Input id="page-length-min" inputMode="numeric" {...register("lengthMin")} />
        </FormField>
        <FormField id="page-length-max" label={t("pages.length_max")} error={errors.lengthMax?.message}>
          <Input id="page-length-max" inputMode="numeric" {...register("lengthMax")} />
        </FormField>
      </div>
    </>
  );
}
