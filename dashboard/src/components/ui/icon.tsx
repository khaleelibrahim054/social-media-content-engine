import {
  AlertTriangle, ArrowLeft, Calendar, Check, CheckCircle, ChevronLeft, ChevronRight, ClipboardList, Copy, Download,
  ExternalLink, Film, Gauge, GripVertical, History, Image as ImageIcon, KeyRound, LayoutDashboard, ListChecks, LogIn,
  LogOut, Menu, MessageSquare, MoveDown, MoveUp, Pencil, Plus, RefreshCw, RotateCcw, Settings, Shield, Sparkles,
  Trash2, Upload, User, Users, X, XCircle, BarChart3, FileText, Plug, type LucideIcon,
} from "lucide-react";

const ICONS = {
  signIn: LogIn, signOut: LogOut, overview: LayoutDashboard, calendar: Calendar, approvals: ListChecks, pages: FileText,
  plan: ClipboardList, metrics: BarChart3, jobs: Gauge, users: Users, roles: Shield, audit: History, settings: Settings,
  profile: User, menu: Menu, close: X, add: Plus, edit: Pencil, delete: Trash2, check: Check, approve: CheckCircle,
  drop: XCircle, comment: MessageSquare, reschedule: Calendar, retry: RotateCcw, regenerate: RefreshCw,
  warning: AlertTriangle, next: ChevronRight, previous: ChevronLeft, back: ArrowLeft, external: ExternalLink,
  download: Download, upload: Upload, copy: Copy, drag: GripVertical, up: MoveUp, down: MoveDown, key: KeyRound,
  video: Film, image: ImageIcon, generate: Sparkles, test: Plug,
} satisfies Record<string, LucideIcon>;

export type IconName = keyof typeof ICONS;

export function Icon({ name, className, size = 16 }: { name: IconName; className?: string; size?: number }) {
  const Glyph = ICONS[name];
  return <Glyph aria-hidden="true" className={className} size={size} />;
}
