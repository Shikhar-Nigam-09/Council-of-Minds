import { motion } from 'framer-motion'
import { FileText } from 'lucide-react'
import { cn } from '@/lib/utils'

interface SourceCardProps {
  documentName: string
  chunkText: string
  relevanceScore: number
  className?: string
}

export function SourceCard({ documentName, chunkText, relevanceScore, className }: SourceCardProps) {
  const percentage = (relevanceScore * 100).toFixed(1)

  return (
    <motion.div 
      whileHover={{ y: -2 }}
      className={cn("p-4 rounded-xl glass border border-border/50 hover:border-primary/40 transition-all flex flex-col gap-3", className)}
    >
      <div className="flex justify-between items-start gap-4">
        <div className="flex items-center gap-2 text-primary font-medium truncate">
          <FileText className="w-4 h-4 shrink-0" />
          <span className="truncate text-sm" title={documentName}>{documentName}</span>
        </div>
        <div className="shrink-0 px-2 py-0.5 rounded text-[10px] font-bold bg-primary/10 text-primary border border-primary/20">
          {percentage}% Match
        </div>
      </div>
      
      <div className="text-xs text-muted-foreground leading-relaxed line-clamp-3 italic bg-secondary/20 p-2 rounded-lg border border-border/30">
        "...{chunkText}..."
      </div>
    </motion.div>
  )
}
