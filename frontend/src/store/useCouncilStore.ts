import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export interface AgentWeights {
  logical: number
  rational: number
  practical: number
  spiritual: number
  skeptical: number
}

export interface SessionHistoryItem {
  id: string
  timestamp: string
  question: string
  answer: string
  score: number
}

interface CouncilState {
  weights: AgentWeights
  setWeight: (agent: keyof AgentWeights, value: number) => void
  setAllWeights: (weights: AgentWeights) => void
  history: SessionHistoryItem[]
  addHistory: (item: SessionHistoryItem) => void
  clearHistory: () => void
}

export const useCouncilStore = create<CouncilState>()(
  persist(
    (set) => ({
      weights: {
        logical: 20,
        rational: 20,
        practical: 20,
        spiritual: 20,
        skeptical: 20,
      },
      setWeight: (agent, value) =>
        set((state) => ({ weights: { ...state.weights, [agent]: value } })),
      setAllWeights: (weights) => set({ weights }),
      history: [],
      addHistory: (item) =>
        set((state) => ({ history: [item, ...state.history] })),
      clearHistory: () => set({ history: [] }),
    }),
    { name: 'council-session' }
  )
)
