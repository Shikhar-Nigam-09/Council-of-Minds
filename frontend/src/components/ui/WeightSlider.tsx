import { forwardRef } from 'react'
import { motion } from 'framer-motion'
import { cn } from '@/lib/utils'

interface WeightSliderProps extends React.InputHTMLAttributes<HTMLInputElement> {
  agentName: string
  value: number
  onChange: (e: React.ChangeEvent<HTMLInputElement>) => void
  colorClass?: string
}

export const WeightSlider = forwardRef<HTMLInputElement, WeightSliderProps>(
  ({ agentName, value, onChange, colorClass = "bg-primary", className, ...props }, ref) => {
    return (
      <div className={cn("space-y-3", className)}>
        <div className="flex justify-between items-center text-sm font-medium">
          <span className="capitalize">{agentName}</span>
          <span className="text-muted-foreground w-8 text-right">{value}%</span>
        </div>
        <div className="relative h-2 w-full bg-secondary rounded-full overflow-hidden">
          <motion.div
            className={cn("absolute top-0 left-0 h-full rounded-full", colorClass)}
            initial={{ width: 0 }}
            animate={{ width: `${value}%` }}
            transition={{ type: "spring", stiffness: 300, damping: 30 }}
          />
          <input
            type="range"
            ref={ref}
            min="0"
            max="100"
            value={value}
            onChange={onChange}
            className="absolute top-0 left-0 w-full h-full opacity-0 cursor-pointer"
            {...props}
          />
        </div>
      </div>
    )
  }
)
WeightSlider.displayName = 'WeightSlider'
