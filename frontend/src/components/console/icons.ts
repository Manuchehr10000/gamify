import {
  Award, Camera, Check, ChevronLeft, ChevronRight, CircleAlert, CircleHelp, Clock, Coins, Download, ExternalLink, Eye,
  Flame, GraduationCap, Handshake, Lock, MapPin, Plus, Printer, QrCode, RotateCcw, Search, ShoppingBag, Sparkles, Star,
  Ticket, Timer, Trophy, Upload, UserPlus, Users, WifiOff, X, Zap, type LucideIcon,
} from 'lucide-react'
import type { HeldBadge } from '../../badges'

// The app's line icons (lucide-react), by the names the screens use
export const ICONS = {
  award: Award,
  camera: Camera,
  check: Check,
  'chevron-left': ChevronLeft,
  'chevron-right': ChevronRight,
  alert: CircleAlert,
  quiz: CircleHelp,
  clock: Clock,
  coin: Coins,
  external: ExternalLink,
  eye: Eye,
  flame: Flame,
  cap: GraduationCap,
  handshake: Handshake,
  lock: Lock,
  'map-pin': MapPin,
  printer: Printer,
  qr: QrCode,
  retry: RotateCcw,
  bag: ShoppingBag,
  sparkle: Sparkles,
  star: Star,
  ticket: Ticket,
  timer: Timer,
  trophy: Trophy,
  'user-plus': UserPlus,
  users: Users,
  'wifi-off': WifiOff,
  x: X,
  zap: Zap,
  upload: Upload,
  download: Download,
  search: Search,
  plus: Plus,
} satisfies Record<string, LucideIcon>

export type IconName = keyof typeof ICONS

// Task types and badges in line icons; an unknown type falls back to zap
const TYPE_ICONS: Record<string, IconName> = {
  quiz: 'quiz',
  selfie: 'camera',
  action: 'zap',
  purchase: 'bag',
  registration: 'user-plus',
  networking: 'users',
  crazy: 'sparkle',
  attention: 'eye',
  territory: 'map-pin',
  pre: 'ticket',
}
export const typeIcon = (type: string): IconName => TYPE_ICONS[type] ?? 'zap'

// TAG's five keep their own icons; any other badge takes its rule type's
const BADGE_GLYPHS: Record<string, IconName> = {
  photo_hunter: 'camera',
  networker: 'users',
  erudite: 'cap',
  brand_friend: 'handshake',
  forum_spirit: 'flame',
}
const RULE_GLYPHS: Record<HeldBadge['rule'], IconName> = {
  tasks: 'check',
  all_of_type: 'star',
  quiz_streak: 'quiz',
  bonuses: 'sparkle',
  first_n: 'timer',
  place: 'trophy',
}
export const badgeIcon = (b: HeldBadge): IconName => BADGE_GLYPHS[b.code] ?? RULE_GLYPHS[b.rule] ?? 'award'

// The first number in a translated line («+30 баллов», «до 14:30») is set in the number face (Unbounded), the rest
// in the reading face: the language file keeps whole phrases, so the number is found rather than passed separately
export function splitNumber(text: string): [string, string, string] {
  const m = /[+\u2212-]?\d+(?:[:.,\u00a0\u202f ]\d+)*/.exec(text)
  if (!m) return [text, '', '']
  return [text.slice(0, m.index), m[0], text.slice(m.index + m[0].length)]
}
