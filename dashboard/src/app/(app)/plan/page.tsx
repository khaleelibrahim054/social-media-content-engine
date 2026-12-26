import { Suspense } from "react";
import { PlanView } from "@/features/plan/views/plan-view";

export default function PlanPage() {
  return (
    <Suspense>
      <PlanView />
    </Suspense>
  );
}
