import { motion } from 'framer-motion'
import { Palette, Film, Sparkles, Code, Layers, Gauge } from 'lucide-react'

const features = [
  {
    icon: <Palette className="w-8 h-8" />,
    title: '精致设计',
    description: '现代 UI 设计原则，专业的视觉层次和间距系统',
    gradient: 'from-pink-500 to-rose-500'
  },
  {
    icon: <Film className="w-8 h-8" />,
    title: '电影级动画',
    description: 'Framer Motion + GSAP，打造流畅的交互动效',
    gradient: 'from-violet-500 to-purple-500'
  },
  {
    icon: <Sparkles className="w-8 h-8" />,
    title: 'AI 媒体生成',
    description: '集成 MiniMax API，一键生成图片、视频、音频',
    gradient: 'from-cyan-500 to-blue-500'
  },
  {
    icon: <Code className="w-8 h-8" />,
    title: '现代技术栈',
    description: 'React/Next.js + Tailwind CSS + TypeScript',
    gradient: 'from-emerald-500 to-green-500'
  },
  {
    icon: <Layers className="w-8 h-8" />,
    title: '组件化架构',
    description: '可复用组件，清晰的代码组织结构',
    gradient: 'from-amber-500 to-orange-500'
  },
  {
    icon: <Gauge className="w-8 h-8" />,
    title: '性能优先',
    description: 'GPU 加速动画，懒加载优化，首屏加载 < 1s',
    gradient: 'from-indigo-500 to-blue-500'
  }
]

const container = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: { staggerChildren: 0.15 }
  }
}

const cardVariants = {
  hidden: { opacity: 0, y: 40 },
  show: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.6, ease: 'easeOut' }
  }
}

export default function Features() {
  return (
    <section className="py-24 px-4">
      <div className="max-w-6xl mx-auto">
        {/* 标题 */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="text-center mb-16"
        >
          <h2 className="text-4xl md:text-5xl font-bold mb-4">
            <span className="bg-gradient-to-r from-white to-gray-400 bg-clip-text text-transparent">
              核心技术能力
            </span>
          </h2>
          <p className="text-xl text-gray-400 max-w-2xl mx-auto">
            前端开发所需的全部工具和最佳实践
          </p>
        </motion.div>

        {/* 特性卡片网格 */}
        <motion.div
          variants={container}
          initial="hidden"
          whileInView="show"
          viewport={{ once: true }}
          className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6"
        >
          {features.map((feature, index) => (
            <motion.div
              key={index}
              variants={cardVariants}
              whileHover={{ y: -8, transition: { duration: 0.3 } }}
              className="group relative p-6 rounded-2xl bg-white/5 border border-white/10 backdrop-blur-sm hover:border-white/20 transition-all"
            >
              {/* 悬停发光效果 */}
              <div className={`absolute inset-0 bg-gradient-to-br ${feature.gradient} opacity-0 group-hover:opacity-10 rounded-2xl transition-opacity`} />
              
              {/* 图标 */}
              <div className={`inline-flex p-3 rounded-xl bg-gradient-to-br ${feature.gradient} mb-4 group-hover:scale-110 transition-transform`}>
                <div className="text-white">
                  {feature.icon}
                </div>
              </div>

              {/* 标题 */}
              <h3 className="text-xl font-semibold mb-2 text-white group-hover:text-primary transition-colors">
                {feature.title}
              </h3>

              {/* 描述 */}
              <p className="text-gray-400 leading-relaxed">
                {feature.description}
              </p>

              {/* 底部装饰线 */}
              <div className={`absolute bottom-0 left-0 h-1 bg-gradient-to-r ${feature.gradient} w-0 group-hover:w-full transition-all duration-500 rounded-b-2xl`} />
            </motion.div>
          ))}
        </motion.div>
      </div>
    </section>
  )
}
