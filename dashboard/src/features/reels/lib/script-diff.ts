export type DiffKind = "same" | "changed" | "added" | "removed";

export interface DiffRow {
  field: string;
  scene: number | null;
  kind: DiffKind;
  before: string | null;
  after: string | null;
}

type Raw = Record<string, unknown>;
const SCENE_FIELDS = ["voiceover", "on_screen_text"] as const;

const text = (value: unknown): string | null => (typeof value === "string" ? value : null);
const scenesOf = (script: Raw): Raw[] =>
  Array.isArray(script.scenes) ? script.scenes.filter((s): s is Raw => typeof s === "object" && s !== null) : [];

const row = (field: string, scene: number | null, before: string | null, after: string | null): DiffRow => {
  if (before === null && after !== null) return { field, scene, kind: "added", before, after };
  if (before !== null && after === null) return { field, scene, kind: "removed", before, after };
  return { field, scene, kind: before === after ? "same" : "changed", before, after };
};

/** Compares title, caption and each scene's voiceover / on-screen text of two script versions. */
export function diffScripts(before: Raw, after: Raw): DiffRow[] {
  const rows: DiffRow[] = [
    row("title", null, text(before.title), text(after.title)),
    row("caption", null, text(before.caption), text(after.caption)),
  ];
  const a = scenesOf(before);
  const b = scenesOf(after);
  for (let i = 0; i < Math.max(a.length, b.length); i++) {
    for (const field of SCENE_FIELDS) {
      const left = i < a.length ? (text(a[i][field]) ?? "") : null;
      const right = i < b.length ? (text(b[i][field]) ?? "") : null;
      rows.push(row(field, i + 1, left, right));
    }
  }
  return rows;
}
