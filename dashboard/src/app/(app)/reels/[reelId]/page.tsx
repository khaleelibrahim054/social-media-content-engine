import { Suspense } from "react";
import { ReelDetailView } from "@/features/reels/views/reel-detail-view";

export default async function ReelDetailPage({ params }: { params: Promise<{ reelId: string }> }) {
  const { reelId } = await params;
  return (
    <Suspense>
      <ReelDetailView reelId={reelId} />
    </Suspense>
  );
}
