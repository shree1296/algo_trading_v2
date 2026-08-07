import React from 'react'
import {
  Layers, Target, Star, ShieldCheck, BarChart3, TrendingUp, Brain, Radar,
  Activity, PieChart, Rocket, Clock, Search, SlidersHorizontal, Columns3,
  Maximize2, X, ChevronRight, ChevronLeft, ChevronsLeft, ChevronsRight,
  ChevronDown, DollarSign, Sparkles, HeartPulse, CalendarClock, Check,
  ArrowRight, ArrowUp, ArrowDown, Zap, Circle, type LucideProps,
} from 'lucide-react'

const MAP: Record<string, React.ComponentType<LucideProps>> = {
  layers: Layers, target: Target, star: Star, 'shield-check': ShieldCheck,
  'bar-chart-3': BarChart3, 'trending-up': TrendingUp, brain: Brain, radar: Radar,
  activity: Activity, 'pie-chart': PieChart, rocket: Rocket, clock: Clock,
  search: Search, filter: SlidersHorizontal, columns: Columns3, maximize: Maximize2,
  x: X, 'chevron-right': ChevronRight, 'chevron-left': ChevronLeft,
  'chevrons-left': ChevronsLeft, 'chevrons-right': ChevronsRight, 'chevron-down': ChevronDown,
  'dollar-sign': DollarSign, sparkles: Sparkles, 'heart-pulse': HeartPulse,
  'calendar-clock': CalendarClock, check: Check, 'arrow-right': ArrowRight,
  'arrow-up': ArrowUp, 'arrow-down': ArrowDown, zap: Zap, circle: Circle,
}

interface IconProps extends LucideProps {
  name: string
}

export const Icon: React.FC<IconProps> = ({ name, ...rest }) => {
  const Cmp = MAP[name] ?? Circle
  return <Cmp {...rest} />
}
