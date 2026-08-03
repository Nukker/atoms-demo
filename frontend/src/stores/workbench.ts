import { defineStore } from 'pinia'
import { http } from '@/api/http'
import { openGenerationStream } from '@/api/sse'
import { StreamParser } from '@/api/streamParser'
import { useAuthStore } from '@/stores/auth'
import type { GenerationStatus, Message, Project } from '@/types'

interface WorkbenchState {
  project: Project | null
  messages: Message[]
  status: GenerationStatus
  currentHtml: string
  liveThinking: string
  suggestions: string[]
  errorMessage: string
  elapsedSeconds: number
  _es: EventSource | null
  _timer: number | null
  _parser: StreamParser | null
}

export const useWorkbenchStore = defineStore('workbench', {
  state: (): WorkbenchState => ({
    project: null,
    messages: [],
    status: 'idle',
    currentHtml: '',
    liveThinking: '',
    suggestions: [],
    errorMessage: '',
    elapsedSeconds: 0,
    _es: null,
    _timer: null,
    _parser: null,
  }),
  getters: {
    isBusy: (state) => state.status === 'queued' || state.status === 'streaming',
  },
  actions: {
    reset() {
      this.stopStream()
      this.project = null
      this.messages = []
      this.status = 'idle'
      this.currentHtml = ''
      this.liveThinking = ''
      this.suggestions = []
      this.errorMessage = ''
      this.elapsedSeconds = 0
    },

    async loadProject(projectId: number) {
      const data = await http.get<{ project: Project; messages: Message[] }>(
        `/projects/${projectId}`,
      )
      this.project = data.project
      this.messages = data.messages
      this.currentHtml = data.project.current_html || ''
      // Restore suggestions from the last assistant message.
      const lastAssistant = [...data.messages].reverse().find((m) => m.role === 'assistant')
      this.suggestions = lastAssistant?.suggestions || []
      this.status = 'idle'
    },

    async createProject(title?: string): Promise<Project> {
      const data = await http.post<{ project: Project }>('/projects', { title })
      return data.project
    },

    stopStream() {
      if (this._es) {
        this._es.close()
        this._es = null
      }
      if (this._timer !== null) {
        clearInterval(this._timer)
        this._timer = null
      }
    },

    async generate(prompt: string) {
      if (!this.project || this.isBusy) return
      this.errorMessage = ''
      this.suggestions = []

      // Optimistically append the user's message.
      this.messages.push({
        id: Date.now(),
        project_id: this.project.id,
        role: 'user',
        content: prompt,
        suggestions: [],
        created_at: new Date().toISOString(),
      })

      this.status = 'queued'
      this.liveThinking = ''
      this.elapsedSeconds = 0
      this._parser = new StreamParser()

      let jobId: string
      try {
        const res = await http.post<{ job_id: string }>('/generate', {
          project_id: this.project.id,
          prompt,
        })
        jobId = res.job_id
      } catch (e: any) {
        this.status = 'error'
        this.errorMessage = e?.message || '发起生成失败'
        return
      }

      const auth = useAuthStore()
      const started = Date.now()
      this._timer = window.setInterval(() => {
        this.elapsedSeconds = Math.floor((Date.now() - started) / 1000)
      }, 500)

      this._es = openGenerationStream(jobId, auth.token || '', {
        onOpen: () => {
          this.status = 'streaming'
        },
        onDelta: (text) => {
          this.status = 'streaming'
          this._parser?.push(text)
          if (this._parser) {
            this.liveThinking = this._parser.thinking
            // Live-update preview as HTML streams in.
            if (this._parser.html) this.currentHtml = this._parser.html
          }
        },
        onDone: (payload) => {
          this._parser?.finalize()
          const parsed = this._parser?.result()
          const html = payload.html || parsed?.html || ''
          const thinking = payload.thinking || parsed?.thinking || ''
          const suggestions = payload.suggestions?.length
            ? payload.suggestions
            : parsed?.suggestions || []

          if (html) this.currentHtml = html
          this.suggestions = suggestions
          this.liveThinking = ''

          this.messages.push({
            id: Date.now() + 1,
            project_id: this.project!.id,
            role: 'assistant',
            content: thinking,
            suggestions,
            created_at: new Date().toISOString(),
          })
          if (this.project) this.project.current_html = html
          this.status = 'done'
          this.stopStream()
        },
        onError: (message) => {
          this.status = 'error'
          this.errorMessage = message
          this.liveThinking = ''
          this.stopStream()
        },
      })
    },
  },
})
