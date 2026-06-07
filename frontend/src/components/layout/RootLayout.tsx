import { Outlet } from 'react-router-dom'
import Sidebar from './Sidebar'

export default function RootLayout() {
  return (
    <div className="flex h-screen w-full overflow-hidden bg-background">
      <Sidebar />
      <main className="flex-1 overflow-auto relative">
        <div className="absolute inset-0 bg-gradient-to-br from-background via-background to-secondary/20 -z-10" />
        <div className="h-full w-full p-6">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
