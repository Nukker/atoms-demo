export interface User {
  id: number
  email: string
  created_at: string
}

export interface Project {
  id: number
  user_id?: number
  title: string
  current_html?: string | null
  created_at?: string
  updated_at: string
}

export interface Message {
  id: number
  project_id: number
  role: 'user' | 'assistant'
  content: string
  suggestions: string[]
  created_at: string
}

export type GenerationStatus = 'idle' | 'queued' | 'streaming' | 'done' | 'error'
