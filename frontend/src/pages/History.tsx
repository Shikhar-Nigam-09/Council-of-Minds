import { History as HistoryIcon, Clock, Trash2, ArrowRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { useCouncilStore } from '@/store/useCouncilStore'

export default function History() {
  const history = useCouncilStore(state => state.history)
  const clearHistory = useCouncilStore(state => state.clearHistory)

  return (
    <div className="h-full flex flex-col">
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="p-3 bg-primary/10 rounded-xl">
            <HistoryIcon className="w-6 h-6 text-primary" />
          </div>
          <h1 className="text-3xl font-bold tracking-tight">Query History</h1>
        </div>
        {history.length > 0 && (
          <button 
            onClick={clearHistory}
            className="flex items-center gap-2 px-4 py-2 text-sm font-semibold text-destructive bg-destructive/10 hover:bg-destructive/20 rounded-lg transition-colors"
          >
            <Trash2 className="w-4 h-4" />
            Clear History
          </button>
        )}
      </div>
      
      <div className="flex-1 rounded-2xl border border-border/50 glass p-8 flex flex-col overflow-y-auto">
        {history.length === 0 ? (
          <div className="flex-1 flex flex-col items-center justify-center text-muted-foreground border-2 border-dashed border-border/60 rounded-xl p-8 text-center">
            <HistoryIcon className="w-12 h-12 mb-4 opacity-20" />
            <h3 className="text-lg font-semibold mb-2 text-foreground">No queries yet</h3>
            <p className="max-w-sm mb-6">Consult the Council of Minds to see your session history appear here.</p>
            <Link to="/chat" className="px-6 py-2 bg-primary text-primary-foreground rounded-lg font-medium hover:bg-primary/90 transition-colors">
              Go to Chat
            </Link>
          </div>
        ) : (
          <div className="space-y-4">
            {history.map((item, idx) => (
              <motion.div 
                key={item.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: idx * 0.05 }}
                className="p-6 rounded-xl bg-secondary/20 border border-border/50 hover:border-primary/30 transition-colors group relative"
              >
                <div className="flex justify-between items-start mb-4">
                  <div className="flex items-center gap-2 text-sm text-muted-foreground">
                    <Clock className="w-4 h-4" />
                    {new Date(item.timestamp).toLocaleString()}
                  </div>
                  <div className="px-2 py-1 rounded bg-primary/10 text-primary text-xs font-bold border border-primary/20">
                    Score: {item.score}
                  </div>
                </div>
                
                <h3 className="text-lg font-semibold mb-2">{item.question}</h3>
                <p className="text-sm text-muted-foreground line-clamp-2 leading-relaxed">
                  {item.answer}
                </p>
                
                <Link to={`/chat`} className="absolute inset-0 z-10 flex items-center justify-end pr-6 opacity-0 group-hover:opacity-100 transition-opacity">
                  <div className="w-10 h-10 rounded-full bg-primary flex items-center justify-center text-primary-foreground shadow-lg transform translate-x-4 group-hover:translate-x-0 transition-all">
                    <ArrowRight className="w-5 h-5" />
                  </div>
                </Link>
              </motion.div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
