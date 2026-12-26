import { Suspense } from "react";
import { ApprovalsView } from "@/features/approvals/views/approvals-view";

export default function ApprovalsPage() {
  return (
    <Suspense>
      <ApprovalsView />
    </Suspense>
  );
}
