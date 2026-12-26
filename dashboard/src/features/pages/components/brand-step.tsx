import type { UseFormReturn } from "react-hook-form";
import { FormField } from "@/components/shared/form-field";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { BRAND_FONTS } from "@/constants/enums";
import { t } from "@/lib/i18n";
import { usePickerOptions } from "../hooks/use-picker-options";
import type { PageFormValues } from "../schema";

const COLOURS = ["primary", "secondary"] as const;

export function BrandStep({ form }: { form: UseFormReturn<PageFormValues> }) {
  const { register, watch, formState: { errors } } = form;
  const { voices, emotions } = usePickerOptions(watch("voiceName"), watch("voiceEmotion"));
  return (
    <>
      <div className="grid grid-cols-2 gap-3">
        {COLOURS.map((name) => (
          <FormField key={name} id={`page-${name}`} label={t(`pages.colour_${name}`)} hint={t("pages.colour.hint")} error={errors[name]?.message}>
            <div className="flex items-center gap-2">
              <span aria-hidden="true" className="size-8 shrink-0 rounded border border-border" style={{ background: watch(name) }} />
              <Input id={`page-${name}`} maxLength={7} {...register(name)} />
            </div>
          </FormField>
        ))}
      </div>
      <FormField id="page-font" label={t("pages.font")} error={errors.font?.message}>
        <Select id="page-font" {...register("font")}>
          {BRAND_FONTS.map((font) => <option key={font} value={font}>{font}</option>)}
        </Select>
      </FormField>
      <FormField id="page-voice" label={t("pages.voice")} error={errors.voiceName?.message}>
        <Select id="page-voice" {...register("voiceName")}>
          {voices.map((voice) => <option key={voice} value={voice}>{voice}</option>)}
        </Select>
      </FormField>
      <FormField id="page-emotion" label={t("pages.emotion")} error={errors.voiceEmotion?.message}>
        <Select id="page-emotion" {...register("voiceEmotion")}>
          {emotions.map((emotion) => <option key={emotion} value={emotion}>{emotion}</option>)}
        </Select>
      </FormField>
    </>
  );
}
