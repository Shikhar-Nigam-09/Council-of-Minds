import { motion } from 'framer-motion'
import { Sparkles } from 'lucide-react'
import { cn } from '@/lib/utils'

interface CouncilAnswerProps {
  answer: string
  dominantPerspective?: string
  className?: string
}

export function CouncilAnswer({ answer, dominantPerspective, className }: CouncilAnswerProps) {
  return (
    <motion.div 
      initial={{ opacity: 0, scale: 0.98 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.6 }}
      className={cn("p-8 rounded-2xl bg-gradient-to-br from-primary/10 via-background to-secondary/30 border border-primary/20 shadow-xl shadow-primary/5", className)}
    >
      <div className="flex justify-between items-center mb-6">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-primary text-primary-foreground shadow-md shadow-primary/20">
            <Sparkles className="w-6 h-6" />
          </div>
          <h2 className="font-bold text-2xl bg-clip-text text-transparent bg-gradient-to-r from-foreground to-foreground/70">
            Synthesized Answer
          </h2>
        </div>
        
        {dominantPerspective && (
          <div className="px-4 py-1.5 rounded-full bg-secondary/80 border border-border/50 flex items-center gap-2 shadow-sm backdrop-blur-md">
            <span className="text-xs font-semibold text-muted-foreground uppercase tracking-widest">Dominant</span>
            <span className="text-sm font-bold capitalize text-primary">{dominantPerspective}</span>
          </div>
        )}
      </div>

      <div className="prose prose-sm md:prose-base dark:prose-invert max-w-none">
        <div className="text-foreground/90 leading-relaxed whitespace-pre-wrap font-medium">
          {answer}
        </div>
      </div>
    </motion.div>
  )
}
