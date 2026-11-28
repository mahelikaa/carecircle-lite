import type { Category, Task } from '../api'
import { formatShortDate, formatTime, localDay } from '../time'

type Kind = 'overdue' | 'due' | 'done'

const ICONS: Record<Category, string> = {
  medicine: '💊',
  appointment: '🩺',
  call: '📞',
  other: '📝',
}

interface Props {
  kind: Kind
  title: string
  emptyText: string
  tasks: Task[]
  timeZone: string
  todayDate: string
  busyTaskId: number | null
  onDone: (task: Task) => void
}

export default function TaskGroup({
  kind,
  title,
  emptyText,
  tasks,
  timeZone,
  todayDate,
  busyTaskId,
  onDone,
}: Props) {
  const headingId = `${kind}-heading`

  return (
    <section className={`group ${kind}`} aria-labelledby={headingId}>
      <h2 id={headingId}>
        {title} <span className="count">{tasks.length}</span>
      </h2>

      {tasks.length === 0 ? (
        <p className="empty">{emptyText}</p>
      ) : (
        <ul className="task-list">
          {tasks.map((task) => (
            <li key={task.id} className="task">
              <span className="icon" aria-hidden="true">
                {ICONS[task.category]}
              </span>
              <div className="body">
                <div className="title">{task.title}</div>
                <div className="meta">{describe(task, kind, timeZone, todayDate)}</div>
              </div>
              {kind !== 'done' && (
                <button
                  type="button"
                  onClick={() => onDone(task)}
                  disabled={busyTaskId !== null}
                  aria-label={`Mark ${task.title} done`}
                >
                  {busyTaskId === task.id ? 'Saving…' : 'Done'}
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

function describe(task: Task, kind: Kind, timeZone: string, todayDate: string): string {
  if (kind === 'done' && task.completed_at) {
    return `✓ ${task.completed_by_name} at ${formatTime(task.completed_at, timeZone)}`
  }
  const time = formatTime(task.due_at, timeZone)
  const when =
    localDay(task.due_at, timeZone) === todayDate
      ? time
      : `${formatShortDate(task.due_at, timeZone)}, ${time}`
  return kind === 'overdue' ? `Was due ${when}` : `Due ${when}`
}
