import { Suspense } from "react";
import { MetricsView } from "@/features/metrics/views/metrics-view";

export default function MetricsPage() {
  return (
    <Suspense>
      <MetricsView />
    </Suspense>
  );
}
