import { t } from "@/lib/i18n";
import { cn } from "@/lib/utils";
import { diffScripts, type DiffRow } from "../lib/script-diff";
import type { ReelVersion } from "@/services/types";

const TONE: Record<DiffRow["kind"], string> = {
  same: "",
  changed: "border-amber-400 bg-amber-50 text-amber-900",
  added: "border-green-500 bg-green-50 text-green-900",
  removed: "border-red-500 bg-red-50 text-red-900",
};

export function ScriptDiffView({ before, after }: { before: ReelVersion; after: ReelVersion }) {
  const rows = diffScripts(before.script, after.script).filter((r) => r.kind !== "same");
  if (rows.length === 0) return <p className="text-sm text-muted-foreground">{t("reels.diff.none")}</p>;
  return (
    <ul className="flex flex-col gap-2 text-sm">
      {rows.map((row) => (
        <li key={`${row.field}-${row.scene}`} className={cn("rounded-md border p-2", TONE[row.kind])}>
          <p className="text-xs font-medium">
            {t(`reels.diff.field.${row.field}`)}{row.scene ? ` · ${t("reels.scene", { n: row.scene })}` : ""} — {t(`reels.diff.${row.kind}`)}
          </p>
          {row.before !== null && <p className="line-through">{row.before}</p>}
          {row.after !== null && <p>{row.after}</p>}
        </li>
      ))}
    </ul>
  );
}
