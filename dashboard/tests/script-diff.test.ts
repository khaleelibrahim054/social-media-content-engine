import { diffScripts } from "@/features/reels/lib/script-diff";

const script = (voice: string[], caption = "c") => ({
  title: "t",
  caption,
  scenes: voice.map((v) => ({ voiceover: v, on_screen_text: `${v}!` })),
});

describe("diffScripts", () => {
  it("marks identical scripts as same", () => {
    expect(diffScripts(script(["a"]), script(["a"])).every((r) => r.kind === "same")).toBe(true);
  });

  it("detects changed text and caption", () => {
    const rows = diffScripts(script(["a", "b"]), script(["a", "x"], "new")).filter((r) => r.kind !== "same");
    expect(rows.map((r) => [r.field, r.scene, r.kind])).toEqual([
      ["caption", null, "changed"], ["voiceover", 2, "changed"], ["on_screen_text", 2, "changed"],
    ]);
  });

  it("detects added and removed scenes", () => {
    const added = diffScripts(script(["a"]), script(["a", "b"])).filter((r) => r.kind === "added");
    expect(added).toHaveLength(2);
    const removed = diffScripts(script(["a", "b"]), script(["a"])).filter((r) => r.kind === "removed");
    expect(removed.map((r) => r.scene)).toEqual([2, 2]);
  });
});
