import React, { memo, useEffect, useState } from 'react'

export const SessionClock: React.FC = memo(() => {
  const [now, setNow] = useState<string>(() => new Date().toLocaleTimeString('en-GB'))
  useEffect(() => {
    const id = setInterval(() => setNow(new Date().toLocaleTimeString('en-GB')), 1000)
    return () => clearInterval(id)
  }, [])
  return <time className="session-clock" dateTime={now} data-testid="session-clock">{now}</time>
})
SessionClock.displayName = 'SessionClock'
