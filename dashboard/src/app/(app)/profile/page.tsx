import { Suspense } from "react";
import { ProfileView } from "@/features/profile/views/profile-view";

export default function Page() {
  return (
    <Suspense>
      <ProfileView />
    </Suspense>
  );
}
