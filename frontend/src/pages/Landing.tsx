import { motion } from 'framer-motion'
import { Link } from 'react-router-dom'
import { BrainCircuit, ArrowRight } from 'lucide-react'

export default function Landing() {
  return (
    <div className="min-h-screen flex flex-col items-center justify-center -m-6 relative overflow-hidden">
      <div className="absolute inset-0 bg-gradient-to-br from-background via-secondary/10 to-primary/5 -z-10" />
      
      <motion.div 
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8, ease: "easeOut" }}
        className="flex flex-col items-center max-w-3xl text-center px-4"
      >
        <div className="mb-8 p-4 bg-primary/10 rounded-full glass-dark">
          <BrainCircuit className="w-16 h-16 text-primary" />
        </div>
        
        <h1 className="text-5xl md:text-7xl font-bold tracking-tight mb-6 bg-clip-text text-transparent bg-gradient-to-r from-foreground to-foreground/60">
          Council of Minds
        </h1>
        
        <p className="text-lg md:text-xl text-muted-foreground mb-10 max-w-2xl leading-relaxed">
          Experience multi-agent reasoning. Submit your documents and queries to a panel of distinct AI personas—Logical, Rational, Practical, Spiritual, and Skeptical—for synthesized, robust insights.
        </p>

        <div className="flex gap-4">
          <Link to="/dashboard">
            <motion.button 
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              className="px-8 py-4 rounded-full bg-primary text-primary-foreground font-semibold flex items-center gap-2 shadow-lg hover:shadow-primary/20 transition-shadow"
            >
              Enter Council <ArrowRight className="w-4 h-4" />
            </motion.button>
          </Link>
        </div>
      </motion.div>
    </div>
  )
}
