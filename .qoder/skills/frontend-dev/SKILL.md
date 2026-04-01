---
name: frontend-dev
description: 全栈前端开发技能，涵盖 React/Next.js、Tailwind CSS、Framer Motion 动画、Three.js 3D 效果、p5.js 生成艺术。用于构建落地页、营销站点、产品页面、数据仪表盘，或需要高级 UI 设计、电影级动画、生成式艺术时。
---

# Frontend Studio

全栈前端开发，融合高级 UI 设计、电影级动画、AI 媒体资源生成、说服力文案和生成艺术。

## 技术栈

| 类别 | 技术 |
|------|------|
| 框架 | React / Next.js |
| 样式 | Tailwind CSS |
| 动画 | Framer Motion, GSAP, Lottie |
| 3D | Three.js |
| 生成艺术 | p5.js |
| 媒体生成 | MiniMax API (图片/视频/音频/音乐/TTS) |

## 项目初始化

```bash
# Next.js
npx create-next-app@latest my-app --typescript --tailwind --eslint
cd my-app

# React + Vite
npm create vite@latest my-app -- --template react-ts
npm install -D tailwindcss postcss autoprefixer
npx tailwindcss init -p
```

## Tailwind 配置

```js
// tailwind.config.js
module.exports = {
  content: ['./app/**/*.{js,ts,jsx,tsx}', './components/**/*.{js,ts,jsx,tsx}'],
  theme: { extend: {} },
  plugins: [require('@tailwindcss/typography')],
}
```

## 核心组件模式

### 响应式布局
```jsx
<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
  {items.map(item => <Card key={item.id} {...item} />)}
</div>
```

### 动画入口
```tsx
// 视口内动画
<motion.div
  initial={{ opacity: 0, y: 20 }}
  whileInView={{ opacity: 1, y: 0 }}
  viewport={{ once: true }}
  transition={{ duration: 0.6 }}
>
  Content
</motion.div>
```

### 3D 场景
```tsx
<Canvas>
  <OrbitControls enableZoom={false} />
  <ambientLight intensity={0.5} />
  <Box rotation={[0, Math.PI / 4, 0]}>
    <meshStandardMaterial color="#6366f1" />
  </Box>
</Canvas>
```

## 动画工具选择

| 场景 | 工具 |
|------|------|
| React 组件动画 | Framer Motion |
| 时间轴/滚动动画 | GSAP |
| SVG 动画 | SVG + CSS / GSAP |
| 3D 场景 | Three.js |
| 数据可视化动画 | Recharts + Framer |
| 视频/音频 | 原生 + 事件控制 |

## 动画最佳实践

- 使用 `React.memo` 包装持续动画组件
- 仅动画 GPU 属性：`transform`, `opacity`
- 遵守 `prefers-reduced-motion`
- 清理 `useEffect` 中的动画
- 避免混合 GSAP 和 Framer Motion

```tsx
useEffect(() => {
  const timer = setInterval(animate, 1000)
  return () => clearInterval(timer) // 清理
}, [])
```

## AI 媒体生成 (MiniMax API)

```bash
# 安装 CLI
pip install minimax-cli

# 配置
minimax configure --api-key YOUR_API_KEY

# 生成图片
minimax image "a serene mountain landscape" --output ./public/images/

# 生成视频
minimax video --prompt "sunrise over ocean" --output ./videos/

# 文字转语音
minimax tts --text "欢迎使用我们的产品" --voice "friendly-voice" --output ./audio/

# 生成音乐
minimax music --lyrics "你的歌词" --output ./music/
```

## 媒体资产检查清单

- [ ] 无占位符图片（禁止 unsplash, picsum, placeholder）
- [ ] 所有媒体文件存在于本地 `assets/` 目录
- [ ] 媒体生成前确认 prompt

## 文案框架 (AIDA)

```
ATTENTION:  吸引眼球的标题（承诺或痛点）
INTEREST:   详细阐述问题
DESIRE:     展示转变和价值
ACTION:     明确的行动号召
```

### 标题公式

| 类型 | 示例 |
|------|------|
| 承诺 | "30天内转化率翻倍" |
| 问句 | "还在浪费每周10小时？" |
| 数字 | "7个正在扼杀转化的错误" |
| 转变 | "从50到500潜在客户" |

### CTA 按钮

**好的:** "开始免费试用" "立即获取模板" "预约咨询"

**坏的:** "提交" "点击这里" "了解更多"

## 生成艺术 (p5.js)

### 静态模式
- 单一页面，高视觉化
- 重复图案，完美形状
- 简洁排版
- 输出: `.pdf` 或 `.png`

### 交互模式
```js
// 种子随机性
function setup() {
  createCanvas(800, 800);
  randomSeed(42);
  noiseSeed(42);
}

function draw() {
  // 使用 random() 和 noise() 生成程序化图案
}
```

## 质量检查清单

### 设计
- [ ] 移动端布局正常 (`w-full`, `px-4`)
- [ ] 使用 `min-h-[100dvh]` 而非 `h-screen`
- [ ] 提供空状态、加载状态、错误状态

### 动画
- [ ] 根据场景正确选择动画工具
- [ ] 不混用 GSAP 和 Framer Motion
- [ ] 所有 useEffect 有清理函数
- [ ] 遵守 prefers-reduced-motion

### 依赖
- [ ] package.json 中声明所有依赖
- [ ] 无占位符 URL

## 快速参考

| 需求 | 方案 |
|------|------|
| 页面动画入场 | Framer Motion + whileInView |
| 滚动同步动画 | GSAP ScrollTrigger |
| 3D 产品展示 | Three.js + React Three Fiber |
| 数据图表 | Recharts |
| 背景动画 | CSS + Framer Motion |
| 媒体生成 | MiniMax API |

---

*React/Next.js 是 Meta Platforms, Inc. 和 Vercel, Inc. 的商标。Tailwind CSS 是 Tailwind Labs Inc. 的商标。GSAP/GreenSock 是 GreenSock Inc. 的商标。Three.js, Framer Motion 等均为各自所有者的商标。*
