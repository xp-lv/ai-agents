import { motion } from 'framer-motion'
import { Sparkles, Zap, Shield } from 'lucide-react'

const container = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: { staggerChildren: 0.2 }
  }
}

const item = {
  hidden: { opacity: 0, y: 30 },
  show: { opacity: 1, y: 0, transition: { duration: 0.8, ease: 'easeOut' } }
}

export default function Hero() {
  return (
    <section className="relative min-h-[100dvh] flex items-center justify-center px-4 overflow-hidden">
      {/* 背景装饰 */}
      <div className="absolute inset-0 overflow-hidden">
        <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-primary/20 rounded-full blur-[128px] animate-pulse-slow" />
        <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-secondary/20 rounded-full blur-[128px] animate-pulse-slow" style={{ animationDelay: '2s' }} />
        <div className="absolute top-1/2 right-1/3 w-64 h-64 bg-accent/10 rounded-full blur-[100px] animate-float" />
      </div>

      {/* 内容 */}
      <motion.div
        variants={container}
        initial="hidden"
        animate="show"
        className="relative z-10 max-w-5xl mx-auto text-center"
      >
        {/* 标签 */}
        <motion.div variants={item} className="inline-flex items-center gap-2 px-4 py-2 mb-8 rounded-full bg-white/5 border border-white/10 backdrop-blur-sm">
          <Sparkles className="w-4 h-4 text-primary" />
          <span className="text-sm text-gray-300">frontend-dev Skill 演示</span>
        </motion.div>

        {/* 主标题 */}
        <motion.h1 variants={item} className="text-5xl md:text-7xl font-bold mb-6 leading-tight">
          <span className="bg-gradient-to-r from-white via-gray-200 to-gray-400 bg-clip-text text-transparent">
            构建震撼的
          </span>
          <br />
          <span className="bg-gradient-to-r from-primary via-secondary to-accent bg-clip-text text-transparent">
            前端体验
          </span>
        </motion.h1>

        {/* 副标题 - AIDA 框架 */}
        <motion.p variants={item} className="text-xl md:text-2xl text-gray-400 mb-12 max-w-2xl mx-auto leading-relaxed">
          融合高级 UI 设计、电影级动画、AI 生成媒体
          <br />
          打造让人印象深刻的产品页面
        </motion.p>

        {/* CTA 按钮 */}
        <motion.div variants={item} className="flex flex-col sm:flex-row gap-4 justify-center">
          <motion.button
            whileHover={{ scale: 1.05, boxShadow: '0 0 30px rgba(99, 102, 241, 0.5)' }}
            whileTap={{ scale: 0.95 }}
            className="px-8 py-4 bg-gradient-to-r from-primary to-secondary rounded-xl font-semibold text-lg flex items-center justify-center gap-2"
          >
            <Zap className="w-5 h-5" />
            开始探索
          </motion.button>
          <motion.button
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            className="px-8 py-4 bg-white/5 border border-white/20 rounded-xl font-semibold text-lg flex items-center justify-center gap-2 hover:bg-white/10 transition-colors"
          >
            <Shield className="w-5 h-5" />
            了解更多
          </motion.button>
        </motion.div>

        {/* 滚动提示 */}
        <motion.div
          variants={item}
          className="absolute bottom-8 left-1/2 -translate-x-1/2 flex flex-col items-center gap-2 text-gray-500"
          animate={{ y: [0, 10, 0] }}
          transition={{ duration: 2, repeat: Infinity }}
        >
          <span className="text-sm">向下滚动</span>
          <div className="w-6 h-10 border-2 border-gray-600 rounded-full flex justify-center pt-2">
            <div className="w-1.5 h-3 bg-gray-500 rounded-full" />
          </div>
        </motion.div>
      </motion.div>
    </section>
  )
}
