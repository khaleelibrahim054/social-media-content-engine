import { Suspense } from "react";
import { CalendarView } from "@/features/calendar/views/calendar-view";

export default function CalendarPage() {
  return (
    <Suspense>
      <CalendarView />
    </Suspense>
  );
}
