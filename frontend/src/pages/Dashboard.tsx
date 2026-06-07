import { motion } from 'framer-motion'
import { LayoutDashboard } from 'lucide-react'
import { useCouncilStore } from '@/store/useCouncilStore'
import { useDocuments } from '@/hooks/useApi'

export default function Dashboard() {
  const history = useCouncilStore(state => state.history)
  const totalQueries = history.length
  
  const avgScore = totalQueries > 0 
    ? (history.reduce((acc, curr) => acc + curr.score, 0) / totalQueries).toFixed(0)
    : 0

  const { data: docsData } = useDocuments()
  const docCount = docsData?.total || 0

  return (
    <div className="h-full flex flex-col">
      <div className="flex items-center gap-3 mb-8">
        <div className="p-3 bg-primary/10 rounded-xl">
          <LayoutDashboard className="w-6 h-6 text-primary" />
        </div>
        <h1 className="text-3xl font-bold tracking-tight">Dashboard</h1>
      </div>
      
      <motion.div 
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className="grid grid-cols-1 md:grid-cols-3 gap-6"
      >
        <div className="p-6 rounded-2xl glass border border-border/50 shadow-sm flex flex-col items-center justify-center text-center">
          <h3 className="text-lg font-semibold mb-2">Total Queries</h3>
          <p className="text-4xl font-bold text-primary">{totalQueries}</p>
        </div>
        <div className="p-6 rounded-2xl glass border border-border/50 shadow-sm flex flex-col items-center justify-center text-center">
          <h3 className="text-lg font-semibold mb-2">Avg Confidence</h3>
          <p className="text-4xl font-bold text-primary">{avgScore}%</p>
        </div>
        <div className="p-6 rounded-2xl glass border border-border/50 shadow-sm flex flex-col items-center justify-center text-center">
          <h3 className="text-lg font-semibold mb-2">Documents Indexed</h3>
          <p className="text-4xl font-bold text-primary">{docCount}</p>
          <p className="text-xs text-muted-foreground mt-2">See FAISS store</p>
        </div>
      </motion.div>

      <div className="mt-8 flex-1 rounded-2xl border border-border/50 glass p-8 flex items-center justify-center text-muted-foreground text-center">
        Welcome to the Council of Minds.<br/>
        Start by configuring your Agent Weights in Settings, then consult the Council in Chat.
      </div>
    </div>
  )
}
