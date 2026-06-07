import { NavLink } from 'react-router-dom'
import { LayoutDashboard, MessageSquare, BookOpen, History, Settings, BrainCircuit } from 'lucide-react'
import { cn } from '../../lib/utils'
import { useTheme } from './ThemeProvider'
import { useAuthStore } from '../../store/useAuthStore'

const navItems = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'Council Chat', href: '/chat', icon: MessageSquare },
  { name: 'Knowledge Base', href: '/knowledge', icon: BookOpen },
  { name: 'History', href: '/history', icon: History },
  { name: 'Settings', href: '/settings', icon: Settings },
]

export default function Sidebar() {
  const { theme, setTheme } = useTheme()

  return (
    <div className="flex h-screen w-64 flex-col border-r border-border/40 bg-card/50 glass-dark">
      <div className="flex h-16 items-center px-6 border-b border-border/40">
        <div className="flex items-center gap-2 font-bold text-lg tracking-tight text-foreground">
          <BrainCircuit className="h-6 w-6 text-primary" />
          <span>Council of Minds</span>
        </div>
      </div>
      
      <div className="flex-1 py-6 px-4 flex flex-col gap-2">
        {navItems.map((item) => {
          const Icon = item.icon
          return (
            <NavLink
              key={item.name}
              to={item.href}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 px-3 py-2 rounded-md transition-all duration-200 text-sm font-medium",
                  isActive 
                    ? "bg-primary text-primary-foreground shadow-md" 
                    : "text-muted-foreground hover:bg-secondary hover:text-foreground"
                )
              }
            >
              <Icon className="h-4 w-4" />
              {item.name}
            </NavLink>
          )
        })}
      </div>

      <div className="p-4 border-t border-border/40 space-y-2">
        <div className="flex items-center justify-between p-2 rounded-lg bg-secondary/50 border border-border/40">
          <span className="text-xs font-medium text-muted-foreground">Theme</span>
          <select
            value={theme}
            onChange={(e) => setTheme(e.target.value as any)}
            className="text-xs bg-transparent border-none outline-none text-foreground cursor-pointer"
          >
            <option value="dark">Dark</option>
            <option value="light">Light</option>
            <option value="system">System</option>
          </select>
        </div>
        <button
          onClick={() => useAuthStore.getState().logout()}
          className="w-full flex items-center justify-center gap-2 p-2 rounded-lg bg-destructive/10 text-destructive text-xs font-bold uppercase tracking-wider hover:bg-destructive/20 transition-colors"
        >
          Logout
        </button>
      </div>
    </div>
  )
}
