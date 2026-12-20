import { useState } from 'react';
import { siteNow, type LocalDate } from '../../../lib/sun/solar';

// Date and time for the real sun in the 3D scene (the "sun" tool)
export function useSunClock() {
  const [now] = useState(siteNow);
  const [date, setDate] = useState<LocalDate>({ y: now.y, m: now.m, d: now.d });
  const [minutes, setMinutes] = useState(now.min);
  const [playing, setPlaying] = useState(false);
  return { date, setDate, minutes, setMinutes, playing, setPlaying };
}
export type SunClock = ReturnType<typeof useSunClock>;
