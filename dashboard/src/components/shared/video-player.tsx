"use client";

import { useReelMedia } from "@/features/reels/hooks/use-reel-media";
import { t } from "@/lib/i18n";

/** Plays one reel version. Signed URLs are fetched per version, so they are always fresh. */
export function VideoPlayer({ reelId, version }: { reelId: string; version: number }) {
  const { data, error } = useReelMedia(reelId, version);
  const source = data?.previewUrl ?? data?.videoUrl ?? null;
  if (!source) {
    const message = error ? t("player.error") : data ? t("player.no_media") : t("common.loading");
    return (
      <div className="flex aspect-[9/16] w-full max-w-60 items-center justify-center rounded-md border border-dashed border-border p-3 text-center text-sm text-muted-foreground">
        {message}
      </div>
    );
  }
  return (
    <video
      key={source}
      controls
      playsInline
      preload="metadata"
      poster={data?.thumbnailUrl ?? undefined}
      src={source}
      aria-label={t("player.label", { version })}
      className="aspect-[9/16] w-full max-w-60 rounded-md bg-black"
    />
  );
}
