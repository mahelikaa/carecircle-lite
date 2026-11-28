import { useEffect, useRef, useState, type FormEvent } from 'react'

import { assistantStreamUrl } from '../api'

interface Props {
  recipientName: string
}

export default function AskToday({ recipientName }: Props) {
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState('')
  const [streaming, setStreaming] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const sourceRef = useRef<EventSource | null>(null)

  useEffect(() => () => sourceRef.current?.close(), [])

  const suggestions = ["What's left today?", `Did ${recipientName} miss anything?`, 'Who did what?']

  function ask(text: string) {
    const q = text.trim()
    if (!q || streaming) return

    setQuestion(q)
    setAnswer('')
    setError(null)
    setStreaming(true)

    const source = new EventSource(assistantStreamUrl(q))
    sourceRef.current = source

    source.onmessage = (event) => {
      const { text } = JSON.parse(event.data) as { text: string }
      setAnswer((previous) => previous + text)
    }
    source.addEventListener('done', () => {
      source.close()
      setStreaming(false)
    })
    source.onerror = () => {
      source.close()
      setStreaming(false)
      setError('The assistant could not answer just now. Please try again.')
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    ask(question)
  }

  return (
    <section className="panel" aria-labelledby="ask-heading">
      <h2 id="ask-heading">Ask about today</h2>
      <form onSubmit={handleSubmit} className="row">
        <label htmlFor="ask-input" className="visually-hidden">
          Your question
        </label>
        <input
          id="ask-input"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="e.g. What's left today?"
          maxLength={300}
        />
        <button type="submit" disabled={streaming || !question.trim()}>
          {streaming ? '…' : 'Ask'}
        </button>
      </form>

      <div className="suggestions">
        {suggestions.map((s) => (
          <button key={s} type="button" onClick={() => ask(s)} disabled={streaming}>
            {s}
          </button>
        ))}
      </div>

      <p className={answer ? 'answer' : 'answer placeholder'} aria-live="polite">
        {answer || 'The answer will appear here, word by word.'}
      </p>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </section>
  )
}
