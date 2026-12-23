import { useEffect, useState } from 'react'
import type { Health } from './api/types'

const labels = { checking: '正在检测后端', online: '后端已连接', offline: '后端未连接' }

function useHealth() {
  const [state, setState] = useState<keyof typeof labels>('checking')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    let active = true
    const timer = window.setTimeout(() => controller.abort(), 5000)
    async function check() {
      try {
        const response = await fetch('/api/v1/health', {
          signal: controller.signal,
          cache: 'no-store',
        })
        if (!response.ok) throw new Error('API unavailable')
        const data: Health = await response.json()
        if (active) setState(data.status === 'ok' ? 'online' : 'offline')
      } catch {
        if (active) setState('offline')
      } finally {
        window.clearTimeout(timer)
      }
    }
    void check()
    return () => {
      active = false
      controller.abort()
      window.clearTimeout(timer)
    }
  }, [attempt])

  return { state, retry: () => { setState('checking'); setAttempt(n => n + 1) } }
}

export default function App() {
  const { state, retry } = useHealth()
  return (
    <main>
      <section aria-labelledby="title">
        <svg viewBox="0 0 184 116" className="mascot" aria-hidden="true">
          <defs>
            <linearGradient id="ocean" x1="0" y1="0" x2="0.6" y2="1">
              <stop stopColor="#83d8ff"/><stop offset="1" stopColor="#2461ed"/>
            </linearGradient>
          </defs>
          <ellipse cx="88" cy="107" rx="46" ry="4" fill="#dfebff"/>
          <path fill="#ffc458" d="M18 40q1 9 10 10-9 1-10 10-1-9-10-10 9-1 10-10M142 20l2 6 6 2-6 2-2 6-2-6-6-2 6-2Z"/>
          <path fill="url(#ocean)" d="M36 62C35 26 91 17 113 48c12 17 23 14 28 12-4-10 2-18 12-21l-1 13q11-5 20 0-6 15-24 15C124 113 39 106 36 62Z"/>
          <path fill="#dceeff" d="M40 72q21-16 48 3t48 5c-22 24-76 25-96-8Z"/>
          <path fill="#2659cf" d="M98 73q10 22 32 11-10-12-23-12Z"/>
          <g fill="#10387c"><ellipse cx="57" cy="56" rx="3.5" ry="5"/><ellipse cx="86" cy="56" rx="3.5" ry="5"/>
            <path d="M66 62q5 6 10 0" stroke="#10387c" strokeWidth="2.2" fill="none" strokeLinecap="round"/>
            <path d="M47 21v18q18-9 43-5V19Z"/><path fill="#2455bf" d="M27 20 63 4l42 10-35 15Z"/>
          </g>
          <path d="M65 16 36 25v15" stroke="#ffba42" strokeWidth="2" fill="none"/><circle cx="36" cy="40" r="3" fill="#ffba42"/>
        </svg>
        <h1 id="title"><span>DeepSeek</span> 学习助手</h1>
        <p>开发预览 · 服务连接检查</p>
        <div className="panel">
          <div className="service">
            <div role="status" className={state}><i />{labels[state]}</div>
            <button onClick={retry} disabled={state === 'checking'}>重新检测</button>
          </div>
          <div className="service muted"><div><i />模型尚未接入</div></div>
        </div>
        <p className="hint">{state === 'offline'
          ? '请启动本地 FastAPI 服务（端口 8000），然后重新检测。'
          : '仅检测 API 进程，不会调用模型或读取学生数据。'}</p>
      </section>
    </main>
  )
}
