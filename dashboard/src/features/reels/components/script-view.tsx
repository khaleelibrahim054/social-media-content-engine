import { t } from "@/lib/i18n";
import type { ReelVersion } from "@/services/types";

interface Scene { voiceover?: string; on_screen_text?: string; emotion?: string }

export function ScriptView({ version }: { version: ReelVersion }) {
  const scenes = (Array.isArray(version.script.scenes) ? version.script.scenes : []) as Scene[];
  return (
    <div className="flex flex-col gap-3 text-sm">
      <ol className="flex flex-col gap-2">
        {scenes.map((scene, index) => (
          <li key={index} className="rounded-md border border-border p-2">
            <p className="text-xs text-muted-foreground">{t("reels.scene", { n: index + 1 })}{scene.emotion ? ` · ${scene.emotion}` : ""}</p>
            <p>{scene.voiceover}</p>
            {scene.on_screen_text ? <p className="mt-1 font-medium">{scene.on_screen_text}</p> : null}
          </li>
        ))}
      </ol>
      <div>
        <h4 className="font-medium">{t("reels.caption")}</h4>
        <p className="whitespace-pre-wrap">{version.caption}</p>
        <p className="mt-1 break-words text-muted-foreground">{version.hashtags.join(" ")}</p>
      </div>
      {version.checkProblems.length > 0 && (
        <div role="alert" className="rounded-md border border-amber-400 bg-amber-50 p-2 text-amber-900">
          <h4 className="font-medium">{t("reels.check_problems")}</h4>
          <ul className="list-disc pl-5">{version.checkProblems.map((p) => <li key={p}>{p}</li>)}</ul>
        </div>
      )}
    </div>
  );
}
