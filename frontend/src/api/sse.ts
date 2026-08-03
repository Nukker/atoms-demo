/**
 * Thin wrapper over EventSource for the generation stream.
 * Token rides in the query string because EventSource can't set headers.
 */

export interface SSEHandlers {
  onDelta?: (text: string) => void
  onDone?: (payload: { html: string; suggestions: string[]; thinking: string }) => void
  onError?: (message: string) => void
  onOpen?: () => void
}

export function openGenerationStream(
  jobId: string,
  token: string,
  handlers: SSEHandlers,
): EventSource {
  const url = `/api/generate/${jobId}/stream?token=${encodeURIComponent(token)}`
  const es = new EventSource(url)

  es.addEventListener('open', () => handlers.onOpen?.())

  es.addEventListener('delta', (e: MessageEvent) => {
    try {
      const data = JSON.parse(e.data)
      handlers.onDelta?.(data.text ?? '')
    } catch {
      /* ignore malformed frame */
    }
  })

  es.addEventListener('done', (e: MessageEvent) => {
    try {
      const data = JSON.parse(e.data)
      handlers.onDone?.({
        html: data.html ?? '',
        suggestions: data.suggestions ?? [],
        thinking: data.thinking ?? '',
      })
    } catch {
      /* ignore */
    }
    es.close()
  })

  es.addEventListener('error', (e: MessageEvent) => {
    // Distinguish an app-level error frame (has data) from a transport drop.
    const anyE = e as MessageEvent
    if (anyE.data) {
      try {
        const data = JSON.parse(anyE.data)
        handlers.onError?.(data.message ?? '生成失败')
      } catch {
        handlers.onError?.('生成失败')
      }
      es.close()
    }
    // Transport-level errors: EventSource auto-reconnects; job result is
    // persisted server-side, so we let it retry.
  })

  return es
}
