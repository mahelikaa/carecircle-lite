import { useState, type FormEvent } from 'react'

import type { Category, NewTask } from '../api'
import { nextFullHour, todayAt } from '../time'

const CATEGORIES: { value: Category; label: string }[] = [
  { value: 'medicine', label: '💊 Medicine' },
  { value: 'appointment', label: '🩺 Appointment' },
  { value: 'call', label: '📞 Check-in call' },
  { value: 'other', label: '📝 Other' },
]

interface Props {
  onAdd: (task: NewTask) => Promise<void>
}

export default function AddTaskForm({ onAdd }: Props) {
  const [title, setTitle] = useState('')
  const [category, setCategory] = useState<Category>('medicine')
  const [time, setTime] = useState(nextFullHour)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmed = title.trim()
    if (!trimmed) return

    setSaving(true)
    setError(null)
    try {
      await onAdd({ title: trimmed, category, due_at: todayAt(time) })
      setTitle('')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not add the task.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <section className="panel" aria-labelledby="add-heading">
      <h2 id="add-heading">Add a task for today</h2>
      <form onSubmit={handleSubmit}>
        <div className="field">
          <label htmlFor="task-title">What</label>
          <input
            id="task-title"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g. BP tablet"
            maxLength={200}
            required
          />
        </div>
        <div className="field">
          <label htmlFor="task-category">Type</label>
          <select
            id="task-category"
            value={category}
            onChange={(e) => setCategory(e.target.value as Category)}
          >
            {CATEGORIES.map((c) => (
              <option key={c.value} value={c.value}>
                {c.label}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="task-time">Time</label>
          <input
            id="task-time"
            type="time"
            value={time}
            onChange={(e) => setTime(e.target.value)}
            required
          />
        </div>
        <button type="submit" className="full" disabled={saving}>
          {saving ? 'Adding…' : 'Add task'}
        </button>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
      </form>
    </section>
  )
}
