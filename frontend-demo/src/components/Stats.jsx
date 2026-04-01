import { useEffect, useState } from 'react'
import { motion, useInView } from 'framer-motion'
import { useRef } from 'react'
import { Users, Award, Clock, TrendingUp } from 'lucide-react'

const stats = [
  {
    icon: <Users className="w-6 h-6" />,
    value: 10000,
    suffix: '+',
    label: '活跃开发者'
  },
  {
    icon: <Award className="w-6 h-6" />,
    value: 98,
    suffix: '%',
    label: '客户满意度'
  },
  {
    icon: <Clock className="w-6 h-6" />,
    value: 50,
    suffix: 'ms',
    label: '平均响应时间'
  },
  {
    icon: <TrendingUp className="w-6 h-6" />,
    value: 300,
    suffix: '%',
    label: '转化率提升'
  }
]

function CountUp({ value, suffix, isInView }) {
  const [count, setCount] = useState(0)

  useEffect(() => {
    if (!isInView) return

    let start = 0
    const duration = 2000
    const increment = value / (duration / 16)

    const timer = setInterval(() => {
      start += increment
      if (start >= value) {
        setCount(value)
        clearInterval(timer)
      } else {
        setCount(Math.floor(start))
      }
    }, 16)

    return () => clearInterval(timer)
  }, [isInView, value])

  return <span>{count.toLocaleString()}{suffix}</span>
}

export default function Stats() {
  const ref = useRef(null)
  const isInView = useInView(ref, { once: true, margin: '-100px' })

  return (
    <section className="py-24 px-4 relative">
      {/* 背景装饰 */}
      <div className="absolute inset-0 bg-gradient-to-b from-transparent via-primary/5 to-transparent" />

      <div ref={ref} className="max-w-6xl mx-auto relative z-10">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="text-center mb-16"
        >
          <h2 className="text-4xl md:text-5xl font-bold mb-4">
            <span className="bg-gradient-to-r from-primary to-secondary bg-clip-text text-transparent">
              令人信赖的数据
            </span>
          </h2>
          <p className="text-xl text-gray-400">
            来自真实项目的性能指标
          </p>
        </motion.div>

        <div className="grid grid-cols-2 lg:grid-cols-4 gap-8">
          {stats.map((stat, index) => (
            <motion.div
              key={index}
              initial={{ opacity: 0, scale: 0.8 }}
              whileInView={{ opacity: 1, scale: 1 }}
              viewport={{ once: true }}
              transition={{ duration: 0.5, delay: index * 0.1 }}
              className="text-center"
            >
              {/* 数字 */}
              <div className="text-4xl md:text-5xl font-bold mb-2 bg-gradient-to-r from-white to-gray-300 bg-clip-text text-transparent">
                <CountUp value={stat.value} suffix={stat.suffix} isInView={isInView} />
              </div>
              
              {/* 图标 */}
              <div className="inline-flex p-2 rounded-lg bg-white/5 mb-2">
                <div className="text-primary">
                  {stat.icon}
                </div>
              </div>

              {/* 标签 */}
              <p className="text-gray-400">{stat.label}</p>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  )
}
