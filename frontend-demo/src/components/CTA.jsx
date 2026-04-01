import { motion } from 'framer-motion'
import { ArrowRight, Rocket, Heart } from 'lucide-react'

export default function CTA() {
  return (
    <section className="py-24 px-4">
      <div className="max-w-4xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: 40 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.8 }}
          className="relative p-8 md:p-12 rounded-3xl overflow-hidden"
        >
          {/* 背景 */}
          <div className="absolute inset-0 bg-gradient-to-br from-primary/20 via-secondary/20 to-accent/20 rounded-3xl" />
          <div className="absolute inset-0 backdrop-blur-xl" />
          
          {/* 边框 */}
          <div className="absolute inset-[1px] bg-gradient-to-br from-white/10 to-transparent rounded-3xl" />

          {/* 内容 */}
          <div className="relative z-10 text-center">
            <motion.div
              initial={{ scale: 0 }}
              whileInView={{ scale: 1 }}
              viewport={{ once: true }}
              transition={{ duration: 0.5, type: 'spring' }}
              className="inline-flex p-3 rounded-full bg-gradient-to-r from-primary to-secondary mb-6"
            >
              <Rocket className="w-8 h-8 text-white" />
            </motion.div>

            <h2 className="text-3xl md:text-5xl font-bold mb-4">
              <span className="bg-gradient-to-r from-white to-gray-300 bg-clip-text text-transparent">
                准备好开始了？
              </span>
            </h2>

            <p className="text-xl text-gray-300 mb-8 max-w-2xl mx-auto">
              加入 thousands+ 开发者，使用 frontend-dev Skill 构建下一代 Web 应用
            </p>

            <div className="flex flex-col sm:flex-row gap-4 justify-center">
              <motion.button
                whileHover={{ scale: 1.05, boxShadow: '0 0 40px rgba(99, 102, 241, 0.6)' }}
                whileTap={{ scale: 0.95 }}
                className="group px-8 py-4 bg-gradient-to-r from-primary to-secondary rounded-xl font-semibold text-lg flex items-center justify-center gap-2"
              >
                立即开始
                <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
              </motion.button>

              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                className="px-8 py-4 bg-white/10 border border-white/20 rounded-xl font-semibold text-lg flex items-center justify-center gap-2 hover:bg-white/20 transition-colors"
              >
                <Heart className="w-5 h-5" />
                关注项目
              </motion.button>
            </div>

            {/* 底部装饰 */}
            <div className="mt-12 flex justify-center gap-2 opacity-50">
              {[...Array(5)].map((_, i) => (
                <motion.div
                  key={i}
                  animate={{ y: [0, -10, 0] }}
                  transition={{ duration: 1.5, repeat: Infinity, delay: i * 0.1 }}
                  className="w-2 h-2 rounded-full bg-gradient-to-r from-primary to-secondary"
                />
              ))}
            </div>
          </div>
        </motion.div>
      </div>
    </section>
  )
}
