import request from '@/utils/request'
import { getToken } from '@/utils/auth'

/** 非流式：一次性拿到完整回答 */
export function chatApi(messages) {
  return request.post('/ai/chat', { messages }, { timeout: 60000 })
}

/**
 * 流式对话。
 *
 * 注意这里用的是原生 fetch，不是 axios —— axios 拿不到“边下边读”的流。
 * 浏览器也没有提供 POST 版 EventSource，所以只能自己读 ReadableStream。
 *
 * @param {object}   options
 * @param {Array}    options.messages  消息列表 [{ role, content }]
 * @param {Function} options.onEvent   每解析出一个 SSE 事件就回调 ({ event, data })
 * @param {AbortSignal} options.signal 用来中断本次对话
 */
export async function chatStreamApi({ messages, onEvent, signal }) {
  const response = await fetch('/api/ai/chat/stream', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
      Authorization: `Bearer ${getToken()}`
    },
    body: JSON.stringify({ messages }),
    signal
  })

  if (!response.ok) {
    // 参数校验、权限这些错误还没开始流式输出，会走普通 JSON
    let message = `请求失败（${response.status}）`
    try {
      const body = await response.json()
      message = body.message || body.detail || message
    } catch {
      /* 响应体不是 JSON 就沿用默认提示 */
    }
    throw new Error(message)
  }

  if (!response.body) {
    throw new Error('当前浏览器不支持流式响应')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break

    buffer += decoder.decode(value, { stream: true })

    // SSE 以空行分隔事件；网络分包可能把一行拆开，所以留最后半截在 buffer 里
    const blocks = buffer.split('\n\n')
    buffer = blocks.pop() || ''

    for (const block of blocks) {
      const parsed = parseBlock(block)
      if (parsed) onEvent(parsed)
    }
  }

  // 收尾：最后一个事件可能没有以空行结束
  const tail = parseBlock(buffer)
  if (tail) onEvent(tail)
}

function parseBlock(block) {
  if (!block.trim()) return null

  let event = 'message'
  const dataLines = []

  for (const line of block.split('\n')) {
    if (line.startsWith('event:')) {
      event = line.slice(6).trim()
    } else if (line.startsWith('data:')) {
      dataLines.push(line.slice(5).trim())
    }
  }

  if (!dataLines.length) return null

  let data = {}
  try {
    data = JSON.parse(dataLines.join('\n'))
  } catch {
    data = { content: dataLines.join('\n') }
  }

  return { event, data }
}
