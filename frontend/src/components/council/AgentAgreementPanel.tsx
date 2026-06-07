import { motion } from 'framer-motion'
import { cn } from '@/lib/utils'
import { CheckCircle2, AlertTriangle, XCircle } from 'lucide-react'

interface AgentAgreementPanelProps {
  signals: {
    agentName: string
    signal: 'agree' | 'partial' | 'disagree'
  }[]
  className?: string
}

export function AgentAgreementPanel({ signals, className }: AgentAgreementPanelProps) {
  const agreeCount = signals.filter(s => s.signal === 'agree').length
  const partialCount = signals.filter(s => s.signal === 'partial').length
  const disagreeCount = signals.filter(s => s.signal === 'disagree').length

  const total = signals.length || 1
  const agreementScore = (agreeCount + (partialCount * 0.5)) / total * 100

  return (
    <div className={cn("p-6 rounded-2xl glass border border-border/50", className)}>
      <h3 className="font-semibold text-lg mb-6">Council Consensus</h3>
      
      <div className="flex items-center gap-6 mb-8">
        <div className="flex-1 flex flex-col items-center p-4 rounded-xl bg-emerald-500/10 text-emerald-500 border border-emerald-500/20">
          <CheckCircle2 className="w-8 h-8 mb-2" />
          <span className="text-2xl font-bold">{agreeCount}</span>
          <span className="text-xs uppercase font-semibold tracking-wider">Agree</span>
        </div>
        <div className="flex-1 flex flex-col items-center p-4 rounded-xl bg-amber-500/10 text-amber-500 border border-amber-500/20">
          <AlertTriangle className="w-8 h-8 mb-2" />
          <span className="text-2xl font-bold">{partialCount}</span>
          <span className="text-xs uppercase font-semibold tracking-wider">Partial</span>
        </div>
        <div className="flex-1 flex flex-col items-center p-4 rounded-xl bg-destructive/10 text-destructive border border-destructive/20">
          <XCircle className="w-8 h-8 mb-2" />
          <span className="text-2xl font-bold">{disagreeCount}</span>
          <span className="text-xs uppercase font-semibold tracking-wider">Disagree</span>
        </div>
      </div>

      <div>
        <div className="flex justify-between items-center text-sm font-medium mb-2">
          <span>Overall Alignment</span>
          <span className="text-muted-foreground">{agreementScore.toFixed(0)}%</span>
        </div>
        <div className="h-2 w-full bg-secondary rounded-full overflow-hidden">
          <motion.div
            className="h-full bg-primary rounded-full"
            initial={{ width: 0 }}
            animate={{ width: `${agreementScore}%` }}
            transition={{ duration: 1, ease: "easeOut" }}
          />
        </div>
      </div>
    </div>
  )
}
