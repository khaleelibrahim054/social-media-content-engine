import { LogIn, type LucideIcon } from "lucide-react";

const ICONS = { signIn: LogIn } satisfies Record<string, LucideIcon>;

export type IconName = keyof typeof ICONS;

export function Icon({ name, className, size = 16 }: { name: IconName; className?: string; size?: number }) {
  const Glyph = ICONS[name];
  return <Glyph aria-hidden="true" className={className} size={size} />;
}
