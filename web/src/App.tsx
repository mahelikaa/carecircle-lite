import { useCallback, useEffect, useState } from 'react'

import {
  ApiError,
  completeTask,
  createTask,
  getFamily,
  getToday,
  type FamilyMember,
  type NewTask,
  type Task,
  type Today,
} from './api'
import AddTaskForm from './components/AddTaskForm'
import AskToday from './components/AskToday'
import TaskGroup from './components/TaskGroup'
import WhoAreYou from './components/WhoAreYou'
import { formatDate } from './time'

const MEMBER_KEY = 'carecircle.member'
const REFRESH_MS = 30_000

function loadSavedMember(): FamilyMember | null {
  try {
    const saved = localStorage.getItem(MEMBER_KEY)
    return saved ? (JSON.parse(saved) as FamilyMember) : null
  } catch {
    return null
  }
}

export default function App() {
  const [member, setMember] = useState<FamilyMember | null>(loadSavedMember)
  const [family, setFamily] = useState<FamilyMember[]>([])
  const [today, setToday] = useState<Today | null>(null)
  const [offline, setOffline] = useState(false)
  const [notice, setNotice] = useState<string | null>(null)
  const [busyTaskId, setBusyTaskId] = useState<number | null>(null)

  const refresh = useCallback(async () => {
    try {
      setToday(await getToday())
      setOffline(false)
    } catch {
      setOffline(true)
    }
  }, [])

  useEffect(() => {
    getFamily()
      .then(setFamily)
      .catch(() => setOffline(true))
    refresh()
    const timer = setInterval(refresh, REFRESH_MS)
    return () => clearInterval(timer)
  }, [refresh])

  const me = member && family.some((f) => f.id === member.id) ? member : null

  function pickMember(picked: FamilyMember) {
    localStorage.setItem(MEMBER_KEY, JSON.stringify(picked))
    setMember(picked)
  }

  function changeMember() {
    localStorage.removeItem(MEMBER_KEY)
    setMember(null)
  }

  async function markDone(task: Task) {
    if (!me) return
    setBusyTaskId(task.id)
    setNotice(null)
    try {
      await completeTask(task.id, me.id)
    } catch (error) {
      setNotice(
        error instanceof ApiError && error.status === 409
          ? error.message
          : 'Could not mark that done. Please try again.',
      )
    } finally {
      setBusyTaskId(null)
      await refresh()
    }
  }

  async function addTask(task: NewTask) {
    await createTask(task)
    await refresh()
  }

  if (!today || family.length === 0) {
    return (
      <main className="loading" role="status">
        {offline ? "Can't reach CareCircle. Retrying every 30 seconds…" : 'Loading…'}
      </main>
    )
  }

  if (!me) {
    return <WhoAreYou family={family} onPick={pickMember} />
  }

  const groupProps = {
    timeZone: today.timezone,
    todayDate: today.date,
    busyTaskId,
    onDone: markDone,
  }

  return (
    <main>
      <header className="header">
        <div>
          <h1>{today.recipient_name}'s day</h1>
          <p className="date">{formatDate(today.date)}</p>
        </div>
        <div className="me">
          You are
          <strong>{me.name}</strong>
          <button type="button" className="link-button" onClick={changeMember}>
            Change
          </button>
        </div>
      </header>

      {notice && (
        <div className="notice" role="status">
          <span>{notice}</span>
          <button type="button" onClick={() => setNotice(null)}>
            OK
          </button>
        </div>
      )}
      {offline && (
        <div className="notice" role="status">
          <span>Offline. Showing the last update.</span>
        </div>
      )}

      <TaskGroup
        kind="overdue"
        title="Overdue"
        emptyText="Nothing overdue."
        tasks={today.overdue}
        {...groupProps}
      />
      <TaskGroup
        kind="due"
        title="Still to do"
        emptyText="Nothing else is due today."
        tasks={today.due}
        {...groupProps}
      />
      <TaskGroup
        kind="done"
        title="Done"
        emptyText="Nothing marked done yet today."
        tasks={today.done}
        {...groupProps}
      />

      <AskToday recipientName={today.recipient_name} />
      <AddTaskForm onAdd={addTask} />
    </main>
  )
}
