import { motion } from 'framer-motion'
import { cn } from '@/lib/utils'

interface ConfidenceMeterProps {
  score: number
  label: string
  subscores?: {
    retrieval: number
    agreement: number
    evidence: number
  }
  className?: string
}

export function ConfidenceMeter({ score, label, subscores, className }: ConfidenceMeterProps) {
  // Determine color based on score
  let colorClass = "text-emerald-500"
  let ringClass = "stroke-emerald-500"

  if (score < 40) {
    colorClass = "text-destructive"
    ringClass = "stroke-destructive"
  } else if (score < 70) {
    colorClass = "text-amber-500"
    ringClass = "stroke-amber-500"
  }

  const radius = 40
  const circumference = 2 * Math.PI * radius
  const strokeDashoffset = circumference - (score / 100) * circumference

  return (
    <div className={cn("p-6 rounded-2xl glass border border-border/50 flex flex-col items-center", className)}>
      <h3 className="font-semibold text-lg mb-6 w-full text-left">Confidence Score</h3>
      
      <div className="relative w-40 h-40 flex items-center justify-center mb-6">
        {/* Background track */}
        <svg className="w-full h-full transform -rotate-90">
          <circle
            cx="80"
            cy="80"
            r={radius}
            stroke="currentColor"
            strokeWidth="8"
            fill="transparent"
            className="text-secondary"
          />
          {/* Animated progress circle */}
          <motion.circle
            cx="80"
            cy="80"
            r={radius}
            stroke="currentColor"
            strokeWidth="8"
            fill="transparent"
            strokeLinecap="round"
            className={cn("drop-shadow-md", ringClass)}
            strokeDasharray={circumference}
            initial={{ strokeDashoffset: circumference }}
            animate={{ strokeDashoffset }}
            transition={{ duration: 1.5, ease: "easeOut" }}
          />
        </svg>
        
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className={cn("text-4xl font-bold tracking-tighter", colorClass)}>
            {score}
          </span>
          <span className="text-xs font-semibold uppercase tracking-widest text-muted-foreground mt-1">
            {label}
          </span>
        </div>
      </div>

      {subscores && (
        <div className="w-full grid grid-cols-3 gap-2 mt-2">
          <div className="flex flex-col items-center p-2 rounded-lg bg-secondary/30">
            <span className="text-xs text-muted-foreground mb-1">Retrieval</span>
            <span className="text-sm font-semibold">{(subscores.retrieval * 100).toFixed(0)}%</span>
          </div>
          <div className="flex flex-col items-center p-2 rounded-lg bg-secondary/30">
            <span className="text-xs text-muted-foreground mb-1">Agreement</span>
            <span className="text-sm font-semibold">{(subscores.agreement * 100).toFixed(0)}%</span>
          </div>
          <div className="flex flex-col items-center p-2 rounded-lg bg-secondary/30">
            <span className="text-xs text-muted-foreground mb-1">Evidence</span>
            <span className="text-sm font-semibold">{subscores.evidence} ch</span>
          </div>
        </div>
      )}
    </div>
  )
}
