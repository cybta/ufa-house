import { SunTimeControls } from '../../../components/SunTimeControls';
import { compass, sunAt, sunDay, fmtTime } from '../../../lib/sun/solar';
import type { SunClock } from '../utils/useSunClock';

export function SunPanel({ clock }: { clock: SunClock }) {
  const sun = sunAt(clock.date, clock.minutes);
  const day = sunDay(clock.date);
  return (
    <div
      className="absolute top-4 left-4 z-10 w-[min(30rem,calc(100vw-2rem))] rounded-xl bg-stone-900/90 p-3 text-stone-100 shadow-xl"
      // Keep typing and arrow keys out of movement and scene shortcuts
      onKeyDown={event => event.stopPropagation()}
    >
      <div className="mb-2 flex items-baseline justify-between gap-2">
        <span className="font-semibold">Real sun</span>
        <span className="text-xs text-stone-300">
          sunrise {fmtTime(day.rise)} · sunset {fmtTime(day.set)}
        </span>
      </div>
      <SunTimeControls dark date={clock.date} minutes={clock.minutes} onDate={clock.setDate}
        onMinutes={clock.setMinutes} playing={clock.playing} onPlaying={clock.setPlaying} />
      <div className="mt-2 text-xs text-stone-300">
        {sun.elevation > 0
          ? `Sun ${sun.elevation.toFixed(1)}° high, ${compass(sun.azimuth)} (${Math.round(sun.azimuth)}°)`
          : 'Sun below the horizon'}
        {' · '}city-level position, UTC+5
      </div>
    </div>
  );
}
