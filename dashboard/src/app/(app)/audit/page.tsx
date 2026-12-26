import { Suspense } from "react";
import { AuditView } from "@/features/audit/views/audit-view";

export default function Page() {
  return (
    <Suspense>
      <AuditView />
    </Suspense>
  );
}
