import { Suspense } from "react";
import { UsersView } from "@/features/users/views/users-view";

export default function Page() {
  return (
    <Suspense>
      <UsersView />
    </Suspense>
  );
}
