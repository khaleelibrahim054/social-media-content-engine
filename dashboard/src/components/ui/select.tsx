import * as React from "react";
import { cn } from "@/lib/utils";

/** A styled native select: accessible everywhere and works at 360 px. Values are always picked, never typed. */
export const Select = React.forwardRef<HTMLSelectElement, React.SelectHTMLAttributes<HTMLSelectElement>>(
  ({ className, ...props }, ref) => (
    <select
      ref={ref}
      className={cn("h-10 w-full rounded-md border border-input bg-card px-3 text-sm focus-visible:outline-2 focus-visible:outline-ring", className)}
      {...props}
    />
  ),
);
Select.displayName = "Select";
