import Hero from './components/Hero'
import Features from './components/Features'
import Stats from './components/Stats'
import CTA from './components/CTA'

function App() {
  return (
    <div className="min-h-screen overflow-x-hidden">
      {/* Hero 区域 */}
      <Hero />
      
      {/* 特性展示 */}
      <Features />
      
      {/* 数据统计 */}
      <Stats />
      
      {/* 行动号召 */}
      <CTA />
      
      {/* 页脚 */}
      <footer className="py-8 text-center text-gray-400 border-t border-white/10">
        <p>Powered by frontend-dev Skill</p>
      </footer>
    </div>
  )
}

export default App
