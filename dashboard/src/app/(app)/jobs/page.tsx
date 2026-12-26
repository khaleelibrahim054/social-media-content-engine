import { Suspense } from "react";
import { JobsView } from "@/features/jobs/views/jobs-view";

export default function Page() {
  return (
    <Suspense>
      <JobsView />
    </Suspense>
  );
}
