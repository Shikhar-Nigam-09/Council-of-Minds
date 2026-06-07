import { motion } from 'framer-motion'
import { ShieldAlert, AlertTriangle, Info } from 'lucide-react'
import { cn } from '@/lib/utils'

interface ChallengerCardProps {
  riskLevel: string
  assumptions: string[]
  missingInfo: string[]
  alternativeViews: string[]
  note: string
  className?: string
}

export function ChallengerCard({
  riskLevel,
  assumptions,
  missingInfo,
  alternativeViews,
  note,
  className
}: ChallengerCardProps) {
  
  let riskColor = "text-emerald-500"
  let riskBg = "bg-emerald-500/10"
  let riskBorder = "border-emerald-500/20"

  if (riskLevel.toLowerCase() === 'high') {
    riskColor = "text-destructive"
    riskBg = "bg-destructive/10"
    riskBorder = "border-destructive/20"
  } else if (riskLevel.toLowerCase() === 'medium') {
    riskColor = "text-amber-500"
    riskBg = "bg-amber-500/10"
    riskBorder = "border-amber-500/20"
  }

  return (
    <motion.div 
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className={cn("p-6 rounded-2xl glass border border-border/50", className)}
    >
      <div className="flex justify-between items-center mb-6">
        <div className="flex items-center gap-3 text-destructive">
          <div className="p-2.5 rounded-xl bg-destructive/10">
            <ShieldAlert className="w-5 h-5" />
          </div>
          <h3 className="font-bold text-lg">Challenger Audit</h3>
        </div>
        
        <div className={cn("px-3 py-1.5 rounded-lg border flex items-center gap-2", riskBg, riskBorder)}>
          <span className="text-xs font-semibold uppercase tracking-widest text-muted-foreground">Risk Level</span>
          <span className={cn("text-sm font-bold capitalize", riskColor)}>{riskLevel}</span>
        </div>
      </div>

      <div className="bg-secondary/30 rounded-xl p-4 mb-6 border border-border/50">
        <p className="text-sm italic text-foreground/80 leading-relaxed border-l-2 border-primary/50 pl-4">
          "{note}"
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div>
          <div className="flex items-center gap-2 mb-3 text-amber-500">
            <AlertTriangle className="w-4 h-4" />
            <h4 className="font-semibold text-sm">Assumptions</h4>
          </div>
          <ul className="space-y-2">
            {assumptions.map((item, i) => (
              <li key={i} className="text-sm text-muted-foreground flex items-start gap-2">
                <span className="mt-1.5 w-1 h-1 rounded-full bg-amber-500/50 shrink-0" />
                <span>{item}</span>
              </li>
            ))}
            {assumptions.length === 0 && <li className="text-sm text-muted-foreground/50">None identified</li>}
          </ul>
        </div>

        <div>
          <div className="flex items-center gap-2 mb-3 text-blue-500">
            <Info className="w-4 h-4" />
            <h4 className="font-semibold text-sm">Missing Information</h4>
          </div>
          <ul className="space-y-2">
            {missingInfo.map((item, i) => (
              <li key={i} className="text-sm text-muted-foreground flex items-start gap-2">
                <span className="mt-1.5 w-1 h-1 rounded-full bg-blue-500/50 shrink-0" />
                <span>{item}</span>
              </li>
            ))}
            {missingInfo.length === 0 && <li className="text-sm text-muted-foreground/50">None identified</li>}
          </ul>
        </div>

        <div>
          <div className="flex items-center gap-2 mb-3 text-purple-500">
            <ShieldAlert className="w-4 h-4" />
            <h4 className="font-semibold text-sm">Alternative Views</h4>
          </div>
          <ul className="space-y-2">
            {alternativeViews.map((item, i) => (
              <li key={i} className="text-sm text-muted-foreground flex items-start gap-2">
                <span className="mt-1.5 w-1 h-1 rounded-full bg-purple-500/50 shrink-0" />
                <span>{item}</span>
              </li>
            ))}
            {alternativeViews.length === 0 && <li className="text-sm text-muted-foreground/50">None identified</li>}
          </ul>
        </div>
      </div>
    </motion.div>
  )
}
