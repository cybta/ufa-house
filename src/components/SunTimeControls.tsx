import { useEffect, useRef } from 'react';
import { dateKey, fmtTime, siteNow, sunDay, type LocalDate } from '../lib/sun/solar';

// (The ! marks beat the app's global button styles in index.css.)
// Date, time slider, day presets and a "play the day" button, shared by the
// sun page and the 3D scene's sun tool.
interface Props {
  date: LocalDate;
  minutes: number;
  onDate: (date: LocalDate) => void;
  onMinutes: (min: number) => void;
  playing: boolean;
  onPlaying: (playing: boolean) => void;
  dark?: boolean;
}

const PRESETS: [string, number, number][] = [['Longest day', 6, 21], ['Equinox', 3, 20], ['Shortest day', 12, 21]];

export function SunTimeControls({ date, minutes, onDate, onMinutes, playing, onPlaying, dark }: Props) {
  // Play: run from just before sunrise to just after sunset in about 20 s
  const latest = useRef({ minutes, onMinutes, onPlaying });
  useEffect(() => {
    latest.current = { minutes, onMinutes, onPlaying };
  });
  useEffect(() => {
    if (!playing) return;
    const day = sunDay(date);
    const start = (day.rise ?? 0) - 20, end = (day.set ?? 1440) + 20;
    // Own clock: the parent's minutes only arrive after the next render
    let current = latest.current.minutes;
    if (current < start || current >= end) current = Math.floor(start);
    latest.current.onMinutes(current);
    let frame = 0, last = performance.now();
    const tick = (now: number) => {
      current += ((now - last) / 1000) * ((end - start) / 20);
      last = now;
      if (current >= end) { latest.current.onMinutes(end); latest.current.onPlaying(false); return; }
      latest.current.onMinutes(current);
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [playing, date]);

  const btn = dark
    ? 'cursor-pointer rounded-md! border-0! bg-stone-700! px-2! py-1! text-sm! text-white! hover:bg-stone-600!'
    : 'cursor-pointer rounded-md! border! border-stone-300! bg-stone-100! px-2! py-1! text-sm! text-stone-800! hover:bg-stone-200!';
  const input = dark
    ? 'rounded-md border border-stone-600 bg-stone-800 px-2 py-1 text-sm text-white'
    : 'rounded-md border border-stone-300 bg-white px-2 py-1 text-sm text-stone-800';

  return (
    <div className="grid gap-2">
      <div className="flex flex-wrap items-center gap-2">
        <input type="date" aria-label="Day" className={input} value={dateKey(date)}
          onChange={e => {
            const [y, m, d] = e.target.value.split('-').map(Number);
            if (y) onDate({ y, m, d });
          }} />
        {PRESETS.map(([label, m, d]) => (
          <button key={label} type="button" className={btn} onClick={() => onDate({ y: date.y, m, d })}>{label}</button>
        ))}
        <button type="button" className={btn} onClick={() => {
          const now = siteNow();
          onDate({ y: now.y, m: now.m, d: now.d });
          onMinutes(now.min);
        }}>Now</button>
      </div>
      <div className="flex items-center gap-2">
        <span className="w-14 font-mono text-lg font-semibold tabular-nums">{fmtTime(minutes)}</span>
        <input type="range" aria-label="Time of day" className="grow" min={0} max={1439} step={1}
          value={Math.round(minutes)} onChange={e => { onPlaying(false); onMinutes(Number(e.target.value)); }} />
        <button type="button" className={btn} onClick={() => onPlaying(!playing)}>
          {playing ? '❚❚ Pause' : '▶ Play day'}
        </button>
      </div>
    </div>
  );
}
