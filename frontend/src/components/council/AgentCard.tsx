import { motion } from 'framer-motion'
import { Brain, CheckCircle2, AlertTriangle, XCircle } from 'lucide-react'
import { cn } from '@/lib/utils'

interface AgentCardProps {
  agentName: string
  perspective: string
  keyPoints: string[]
  agreementSignal: 'agree' | 'partial' | 'disagree'
  selfConfidence?: number
  className?: string
  delay?: number
}

const signalConfig = {
  agree: { icon: CheckCircle2, color: 'text-emerald-500', bg: 'bg-emerald-500/10' },
  partial: { icon: AlertTriangle, color: 'text-amber-500', bg: 'bg-amber-500/10' },
  disagree: { icon: XCircle, color: 'text-destructive', bg: 'bg-destructive/10' },
}

export function AgentCard({
  agentName,
  perspective,
  keyPoints,
  agreementSignal,
  selfConfidence,
  className,
  delay = 0
}: AgentCardProps) {
  const SignalIcon = signalConfig[agreementSignal].icon
  const signalColor = signalConfig[agreementSignal].color

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay, duration: 0.5, ease: "easeOut" }}
      className={cn("p-6 rounded-2xl glass border border-border/50 hover:border-primary/30 transition-colors flex flex-col h-full", className)}
    >
      <div className="flex justify-between items-start mb-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-primary/10 text-primary">
            <Brain className="w-5 h-5" />
          </div>
          <div>
            <h3 className="font-bold text-lg capitalize">{agentName} Agent</h3>
            {selfConfidence !== undefined && (
              <span className="text-xs font-medium text-muted-foreground">
                Confidence: {(selfConfidence * 100).toFixed(0)}%
              </span>
            )}
          </div>
        </div>
        <div className={cn("p-2 rounded-lg flex items-center gap-1.5", signalConfig[agreementSignal].bg)}>
          <SignalIcon className={cn("w-4 h-4", signalColor)} />
          <span className={cn("text-xs font-bold uppercase tracking-wider", signalColor)}>
            {agreementSignal}
          </span>
        </div>
      </div>

      <div className="flex-1">
        <p className="text-muted-foreground text-sm leading-relaxed mb-4 line-clamp-4">
          {perspective}
        </p>
        <div className="space-y-2">
          {keyPoints.slice(0, 3).map((point, i) => (
            <div key={i} className="flex items-start gap-2 text-sm">
              <div className="w-1.5 h-1.5 rounded-full bg-primary/50 mt-1.5 shrink-0" />
              <span className="text-foreground/90">{point}</span>
            </div>
          ))}
        </div>
      </div>
    </motion.div>
  )
}
