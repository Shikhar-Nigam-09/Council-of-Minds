import { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { MessageSquare, Loader2, Send } from 'lucide-react'
import { useAskCouncil } from '@/hooks/useApi'
import { useCouncilStore } from '@/store/useCouncilStore'
import { WeightPanel } from '@/components/council/WeightPanel'
import { AgentCard } from '@/components/council/AgentCard'
import { AgentAgreementPanel } from '@/components/council/AgentAgreementPanel'
import { ConfidenceMeter } from '@/components/council/ConfidenceMeter'
import { ChallengerCard } from '@/components/council/ChallengerCard'
import { CouncilAnswer } from '@/components/council/CouncilAnswer'
import { SourceCard } from '@/components/council/SourceCard'

export default function Chat() {
  const [query, setQuery] = useState('')
  const weights = useCouncilStore(state => state.weights)
  const setWeight = useCouncilStore(state => state.setWeight)
  const addHistory = useCouncilStore(state => state.addHistory)
  
  const askMutation = useAskCouncil()
  const scrollRef = useRef<HTMLDivElement>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!query.trim()) return

    const totalWeight = Object.values(weights).reduce((a, b) => a + b, 0)
    if (totalWeight !== 100) return

    try {
      const result = await askMutation.mutateAsync({
        question: query,
        weights
      })
      
      // Save to local history
      addHistory({
        id: result.question_id,
        timestamp: new Date().toISOString(),
        question: result.question,
        answer: result.final_answer.text,
        score: result.confidence.score
      })
    } catch (err) {
      console.error(err)
    }
  }

  // Auto-scroll when new results arrive
  useEffect(() => {
    if (askMutation.isSuccess && scrollRef.current) {
      scrollRef.current.scrollTo({ top: 0, behavior: 'smooth' })
    }
  }, [askMutation.isSuccess])

  return (
    <div className="h-full flex flex-col gap-6">
      <div className="flex items-center gap-3 shrink-0">
        <div className="p-3 bg-primary/10 rounded-xl">
          <MessageSquare className="w-6 h-6 text-primary" />
        </div>
        <h1 className="text-3xl font-bold tracking-tight">Council Chat</h1>
      </div>
      
      <div className="flex-1 flex gap-6 min-h-0">
        {/* Main Chat/Results Area */}
        <div className="flex-1 rounded-2xl border border-border/50 glass flex flex-col overflow-hidden relative">
          
          <div ref={scrollRef} className="flex-1 overflow-y-auto p-6 flex flex-col">
            <AnimatePresence mode="wait">
              {!askMutation.data && !askMutation.isPending && (
                <motion.div 
                  initial={{ opacity: 0 }} 
                  animate={{ opacity: 1 }} 
                  exit={{ opacity: 0 }}
                  className="flex-1 flex items-center justify-center text-muted-foreground text-center"
                >
                  <p>Configure your council weights on the right, <br/>then submit a query below.</p>
                </motion.div>
              )}

              {askMutation.isPending && (
                <motion.div 
                  key="loading"
                  initial={{ opacity: 0 }} 
                  animate={{ opacity: 1 }} 
                  exit={{ opacity: 0 }}
                  className="flex-1 flex flex-col items-center justify-center text-primary gap-4"
                >
                  <Loader2 className="w-12 h-12 animate-spin" />
                  <p className="text-lg font-semibold animate-pulse">The Council is deliberating...</p>
                </motion.div>
              )}

              {askMutation.data && (
                <motion.div 
                  key="results"
                  initial={{ opacity: 0, y: 20 }} 
                  animate={{ opacity: 1, y: 0 }} 
                  className="space-y-8 pb-4"
                >
                  <div className="bg-secondary/30 p-4 rounded-xl border border-border/50">
                    <h3 className="text-xs uppercase tracking-wider text-muted-foreground font-semibold mb-2">Original Query</h3>
                    <p className="font-medium text-lg">{askMutation.data.question}</p>
                  </div>

                  <CouncilAnswer 
                    answer={askMutation.data.final_answer.text} 
                    dominantPerspective={askMutation.data.final_answer.dominant_perspective}
                  />

                  <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
                    <div className="xl:col-span-2 space-y-6">
                      <h3 className="text-xl font-bold border-b border-border/40 pb-2">Agent Perspectives</h3>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {askMutation.data.agent_outputs.map((agent: any, idx: number) => (
                          <AgentCard
                            key={agent.agent_name}
                            agentName={agent.agent_name}
                            perspective={agent.perspective}
                            keyPoints={agent.key_points}
                            agreementSignal={agent.agreement_signal}
                            selfConfidence={agent.self_confidence}
                            delay={idx * 0.1}
                          />
                        ))}
                      </div>
                    </div>
                    
                    <div className="space-y-6">
                      <ConfidenceMeter 
                        score={askMutation.data.confidence.score}
                        label="Overall Confidence"
                        subscores={{
                          retrieval: askMutation.data.confidence.retrieval_quality,
                          agreement: askMutation.data.confidence.agent_agreement_score,
                          evidence: askMutation.data.confidence.evidence_count
                        }}
                      />
                      
                      <AgentAgreementPanel 
                        signals={askMutation.data.agent_outputs.map((a: any) => ({
                          agentName: a.agent_name,
                          signal: a.agreement_signal
                        }))}
                      />
                    </div>
                  </div>

                  <div className="pt-4">
                    <ChallengerCard 
                      riskLevel={askMutation.data.challenger.risk_level}
                      assumptions={askMutation.data.challenger.assumptions}
                      missingInfo={askMutation.data.challenger.missing_info}
                      alternativeViews={askMutation.data.challenger.alternative_views}
                      note={askMutation.data.challenger.challenger_note}
                    />
                  </div>

                  {askMutation.data.sources.length > 0 && (
                    <div className="pt-4">
                      <h3 className="text-xl font-bold border-b border-border/40 pb-2 mb-6">Retrieved Context</h3>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {askMutation.data.sources.map((ctx: any, i: number) => (
                          <SourceCard
                            key={i}
                            documentName={ctx.document_name}
                            chunkText={ctx.chunk_text}
                            relevanceScore={ctx.relevance_score || 0}
                          />
                        ))}
                      </div>
                    </div>
                  )}

                </motion.div>
              )}
            </AnimatePresence>
          </div>

          <div className="p-4 border-t border-border/50 bg-card/50 backdrop-blur-md shrink-0">
            {askMutation.isError && (
              <div className="mb-3 text-sm text-destructive text-center font-medium bg-destructive/10 py-2 rounded-lg border border-destructive/20">
                Failed to consult the council. Please ensure weights equal 100% and backend is available.
              </div>
            )}
            <form onSubmit={handleSubmit} className="flex gap-3">
              <input 
                type="text" 
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                disabled={askMutation.isPending}
                placeholder="Ask the council..." 
                className="flex-1 bg-background border border-border rounded-xl px-4 py-3 outline-none focus:ring-2 focus:ring-primary/50 transition-all disabled:opacity-50"
              />
              <button 
                type="submit"
                disabled={askMutation.isPending}
                className="px-6 rounded-xl bg-primary text-primary-foreground font-semibold flex items-center justify-center gap-2 hover:bg-primary/90 disabled:opacity-50 transition-all"
              >
                {askMutation.isPending ? <Loader2 className="w-5 h-5 animate-spin" /> : <Send className="w-5 h-5" />}
              </button>
            </form>
          </div>
        </div>
        
        {/* Sidebar Weights Area */}
        <div className="w-80 shrink-0 hidden lg:flex flex-col">
          <WeightPanel 
            weights={weights} 
            onChange={setWeight}
            className="flex-1 overflow-y-auto"
          />
        </div>
      </div>
    </div>
  )
}
