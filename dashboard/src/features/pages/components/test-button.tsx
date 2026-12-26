"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { ErrorNote } from "@/components/shared/state-notes";
import { useAction } from "@/components/shared/use-action";
import { t } from "@/lib/i18n";
import type { testInstagram } from "@/services/pages-service";
import type { TestResult } from "@/services/types";

export function TestButton({ label, run }: { label: string; run: () => ReturnType<typeof testInstagram> }) {
  const action = useAction();
  const [result, setResult] = useState<TestResult | null>(null);

  const test = async () => {
    setResult(null);
    const response = await action.run(run);
    if (response.ok) setResult(response.data);
  };

  return (
    <div className="flex flex-col gap-1">
      <Button type="button" variant="outline" className="self-start" disabled={action.pending} onClick={test}>
        <Icon name="test" />
        {label}
      </Button>
      {result ? (
        <p role="status" className={result.ok ? "text-sm text-green-800" : "text-sm text-destructive"}>
          {result.ok ? t("pages.test.ok") : t("pages.test.failed")} {result.detail ?? ""}
        </p>
      ) : null}
      <ErrorNote message={action.error} />
    </div>
  );
}
