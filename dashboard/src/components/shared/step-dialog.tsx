"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import { t } from "@/lib/i18n";
import { ErrorNote } from "./state-notes";

export interface Step {
  key: string;
  title: string;
  content: React.ReactNode;
  /** Resolves true when the step's fields are valid; the wizard only advances then. */
  validate?: () => Promise<boolean> | boolean;
}

interface StepDialogProps {
  steps: readonly Step[];
  submitLabel: string;
  pending?: boolean;
  error?: string | null;
  onSubmit: () => void;
}

/** A step wizard: progress indicator, Back / Next with per-step validation, and a final submit. */
export function StepDialog({ steps, submitLabel, pending, error, onSubmit }: StepDialogProps) {
  const [index, setIndex] = useState(0);
  const step = steps[Math.min(index, steps.length - 1)];
  const last = index >= steps.length - 1;

  const advance = async () => {
    if (step.validate && !(await step.validate())) return;
    if (last) onSubmit();
    else setIndex(index + 1);
  };

  return (
    <Card>
      <CardContent className="flex flex-col gap-4 pt-6">
        <ol aria-label={t("steps.progress")} className="flex flex-wrap gap-2 text-sm">
          {steps.map((item, position) => (
            <li
              key={item.key}
              aria-current={position === index ? "step" : undefined}
              className={cn("rounded-full border px-3 py-1", position === index ? "border-primary bg-primary text-primary-foreground" : "border-border")}
            >
              {position + 1}. {item.title}
            </li>
          ))}
        </ol>
        <p className="text-xs text-muted-foreground">{t("steps.position", { current: index + 1, total: steps.length })}</p>
        <section aria-label={step.title} className="flex flex-col gap-4">{step.content}</section>
        <ErrorNote message={error} />
        <div className="flex justify-between gap-2">
          <Button type="button" variant="outline" disabled={index === 0 || pending} onClick={() => setIndex(index - 1)}>{t("steps.back")}</Button>
          <Button type="button" disabled={pending} onClick={advance}>{last ? submitLabel : t("steps.next")}</Button>
        </div>
      </CardContent>
    </Card>
  );
}
