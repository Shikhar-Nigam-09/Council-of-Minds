import { WeightSlider } from '@/components/ui/WeightSlider'
import { cn } from '@/lib/utils'

interface Weights {
  logical: number
  rational: number
  practical: number
  spiritual: number
  skeptical: number
}

interface WeightPanelProps {
  weights: Weights
  onChange: (agent: keyof Weights, value: number) => void
  className?: string
}

const agentColors: Record<keyof Weights, string> = {
  logical: "bg-blue-500",
  rational: "bg-indigo-500",
  practical: "bg-emerald-500",
  spiritual: "bg-purple-500",
  skeptical: "bg-amber-500",
}

export function WeightPanel({ weights, onChange, className }: WeightPanelProps) {
  const total = Object.values(weights).reduce((a, b) => a + b, 0)
  const isBalanced = total === 100

  return (
    <div className={cn("p-6 rounded-2xl glass border border-border/50", className)}>
      <div className="flex justify-between items-center mb-6">
        <h3 className="font-semibold text-lg">Agent Influence Weights</h3>
        <span className={cn(
          "text-sm font-medium px-2.5 py-1 rounded-full",
          isBalanced ? "bg-primary/10 text-primary" : "bg-destructive/10 text-destructive"
        )}>
          Total: {total}%
        </span>
      </div>
      
      <div className="space-y-6">
        {(Object.entries(weights) as [keyof Weights, number][]).map(([agent, value]) => (
          <WeightSlider
            key={agent}
            agentName={agent}
            value={value}
            colorClass={agentColors[agent]}
            onChange={(e) => onChange(agent, parseInt(e.target.value, 10))}
          />
        ))}
      </div>
      
      {!isBalanced && (
        <p className="mt-4 text-sm text-destructive text-center font-medium animate-pulse">
          Weights must exactly equal 100% to submit query.
        </p>
      )}
    </div>
  )
}
