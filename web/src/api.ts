export type Category = 'medicine' | 'appointment' | 'call' | 'other'

export interface Task {
  id: number
  care_recipient_id: number
  title: string
  category: Category
  due_at: string
  status: 'pending' | 'done'
  completed_by: number | null
  completed_by_name: string | null
  completed_at: string | null
}

export interface Today {
  recipient_name: string
  date: string
  timezone: string
  now: string
  overdue: Task[]
  due: Task[]
  done: Task[]
}

export interface FamilyMember {
  id: number
  name: string
}

export interface NewTask {
  title: string
  category: Category
  due_at: string
}

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const message =
      typeof body?.detail === 'string' ? body.detail : 'Something went wrong. Please try again.'
    throw new ApiError(response.status, message)
  }
  return response.json() as Promise<T>
}

export const getToday = () => request<Today>('/today')

export const getFamily = () => request<FamilyMember[]>('/family')

export const createTask = (task: NewTask) =>
  request<Task>('/tasks', { method: 'POST', body: JSON.stringify(task) })

export const completeTask = (taskId: number, memberId: number) =>
  request<Task>(`/tasks/${taskId}/complete`, {
    method: 'POST',
    body: JSON.stringify({ completed_by: memberId }),
  })

export const assistantStreamUrl = (question: string) =>
  `/api/assistant/stream?question=${encodeURIComponent(question)}`
