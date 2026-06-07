import { useState, useEffect } from 'react'
import { Settings as SettingsIcon, Save, Loader2 } from 'lucide-react'
import { usePreferences, useUpdatePreferences } from '@/hooks/useApi'
import { useCouncilStore } from '@/store/useCouncilStore'
import { WeightSlider } from '@/components/ui/WeightSlider'

export default function Settings() {
  const { data: prefData, isLoading: isPrefLoading } = usePreferences()
  const updatePrefMutation = useUpdatePreferences()
  
  // Local state for the settings form
  const [weights, setWeights] = useState({
    logical: 20, rational: 20, practical: 20, spiritual: 20, skeptical: 20
  })
  const setAllStoreWeights = useCouncilStore(state => state.setAllWeights)

  useEffect(() => {
    if (prefData?.default_weights) {
      setWeights(prefData.default_weights)
      setAllStoreWeights(prefData.default_weights)
    }
  }, [prefData, setAllStoreWeights])

  const handleSave = async () => {
    const total = Object.values(weights).reduce((a, b) => a + b, 0)
    if (total !== 100) return alert('Weights must equal 100%')

    try {
      await updatePrefMutation.mutateAsync({ default_weights: weights })
      setAllStoreWeights(weights)
    } catch (err) {
      console.error(err)
    }
  }

  return (
    <div className="h-full flex flex-col max-w-4xl">
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="p-3 bg-primary/10 rounded-xl">
            <SettingsIcon className="w-6 h-6 text-primary" />
          </div>
          <h1 className="text-3xl font-bold tracking-tight">Settings</h1>
        </div>
        <button 
          onClick={handleSave}
          disabled={updatePrefMutation.isPending || isPrefLoading}
          className="flex items-center gap-2 px-6 py-2 bg-primary text-primary-foreground font-semibold rounded-lg hover:bg-primary/90 transition-colors disabled:opacity-50"
        >
          {updatePrefMutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
          Save Changes
        </button>
      </div>
      
      <div className="space-y-6">
        <div className="rounded-2xl border border-border/50 glass p-6">
          <h2 className="text-xl font-semibold mb-4">Account Preferences</h2>
          <div className="space-y-4 text-muted-foreground text-sm">
            Future implementation: API Keys, Theme overrides, Profile settings.
          </div>
        </div>

        <div className="rounded-2xl border border-border/50 glass p-6">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-xl font-semibold">Default Agent Weights</h2>
            <span className="text-sm px-3 py-1 bg-secondary rounded-full font-medium">
              Total: {Object.values(weights).reduce((a, b) => a + b, 0)}%
            </span>
          </div>
          
          {isPrefLoading ? (
            <div className="flex justify-center p-8 text-primary"><Loader2 className="w-8 h-8 animate-spin" /></div>
          ) : (
            <div className="space-y-6 max-w-md">
              {['logical', 'rational', 'practical', 'spiritual', 'skeptical'].map((agent) => (
                <WeightSlider
                  key={agent}
                  agentName={agent}
                  value={weights[agent as keyof typeof weights]}
                  onChange={(e) => setWeights({ ...weights, [agent]: parseInt(e.target.value) })}
                />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
