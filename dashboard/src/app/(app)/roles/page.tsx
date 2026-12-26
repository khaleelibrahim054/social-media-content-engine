import { Suspense } from "react";
import { RolesView } from "@/features/roles/views/roles-view";

export default function Page() {
  return (
    <Suspense>
      <RolesView />
    </Suspense>
  );
}
