import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva("inline-flex items-center rounded-full border px-2 py-0.5 text-xs font-medium", {
  variants: {
    tone: {
      neutral: "border-border bg-card text-foreground",
      info: "border-blue-300 bg-blue-50 text-blue-900",
      warning: "border-amber-300 bg-amber-50 text-amber-900",
      success: "border-green-300 bg-green-50 text-green-900",
      danger: "border-red-300 bg-red-50 text-red-900",
      muted: "border-neutral-300 bg-neutral-100 text-neutral-800",
    },
  },
  defaultVariants: { tone: "neutral" },
});

export type BadgeTone = NonNullable<VariantProps<typeof badgeVariants>["tone"]>;

export function Badge({ tone, className, ...props }: React.HTMLAttributes<HTMLSpanElement> & { tone?: BadgeTone }) {
  return <span className={cn(badgeVariants({ tone }), className)} {...props} />;
}
