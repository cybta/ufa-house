import { useEffect, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { SunTimeControls } from '../../components/SunTimeControls';
import { compass, fmtTime, planSide, rad, siteNow, sunAt, sunDay, type LocalDate } from '../../lib/sun/solar';
import { insideConvex, insidePolygon, PLOT, shadows, sunHoursGrid } from '../../lib/sun/plot';
import { drawElevationChart, drawSunMap, HOURS_GRADIENT } from './drawSunMap';

// The plot from above: where the sun rises and sets, shadows through the day, sun hours per spot.
export default function SunPath() {
  const [now] = useState(siteNow);
  const [date, setDate] = useState<LocalDate>({ y: now.y, m: now.m, d: now.d });
  const [minutes, setMinutes] = useState(now.min);
  const [playing, setPlaying] = useState(false);
  const [trueNorth, setTrueNorth] = useState(false);
  const [show, setShow] = useState({ shadows: true, hours: false, planned: true, paths: true });
  const [tip, setTip] = useState<{ x: number; y: number; text: string[] } | null>(null);

  const mapRef = useRef<HTMLCanvasElement>(null);
  const chartRef = useRef<HTMLCanvasElement>(null);
  const shadowCanvas = useMemo(() => document.createElement('canvas'), []);
  const worldRef = useRef(new DOMMatrix());
  const [plan, setPlan] = useState<HTMLImageElement | null>(null);
  const [size, setSize] = useState(0);

  useEffect(() => {
    const img = new Image();
    img.onload = () => setPlan(img);
    img.src = '/garden/plan.png';
  }, []);
  useEffect(() => {
    const el = mapRef.current!;
    const ro = new ResizeObserver(() => setSize(s => s + 1));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const grid = useMemo(() => sunHoursGrid(date, show.planned), [date, show.planned]);
  const day = useMemo(() => sunDay(date), [date]);
  const sun = sunAt(date, minutes);

  useEffect(() => {
    worldRef.current = drawSunMap(mapRef.current!, shadowCanvas, {
      date, minutes, trueNorth, plan,
      showShadows: show.shadows, showPlanned: show.planned, showPaths: show.paths,
      grid: show.hours ? grid : null,
    });
    drawElevationChart(chartRef.current!, date, minutes);
  }, [date, minutes, trueNorth, show, grid, plan, size, shadowCanvas]);

  const hover = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    const p = worldRef.current.inverse().transformPoint(new DOMPoint(e.clientX - r.left, e.clientY - r.top));
    if (!insidePolygon(PLOT, p.x, p.y)) { setTip(null); return; }
    const i = Math.floor((p.x + 23.95) / grid.cell), j = Math.floor((p.y + 13.95) / grid.cell);
    const shaded = shadows(sun, show.planned).some(poly => insideConvex(poly, p.x, p.y));
    setTip({
      x: e.clientX - r.left + 14, y: e.clientY - r.top + 14,
      text: [
        `x ${p.x.toFixed(1)}, z ${p.y.toFixed(1)}`,
        grid.mask[j]?.[i] ? `${grid.hours[j][i].toFixed(1)} h of sun this day` : 'inside the house',
        sun.elevation <= 0 ? 'night' : shaded ? 'in shade now' : 'in sun now',
      ],
    });
  };

  const daylight = day.rise !== null && day.set !== null ? day.set - day.rise : 0;
  const noonTan = Math.tan(rad(day.maxElevation));
  const up = sun.elevation > 0;
  const facts: [string, string][] = [
    ['Sunrise', day.riseAz === null ? '-' : `${fmtTime(day.rise)} · ${compass(day.riseAz)} ${Math.round(day.riseAz)}° · plan ${planSide(day.riseAz)}`],
    ['Sunset', day.setAz === null ? '-' : `${fmtTime(day.set)} · ${compass(day.setAz)} ${Math.round(day.setAz)}° · plan ${planSide(day.setAz)}`],
    ['Daylight', `${Math.floor(daylight / 60)} h ${Math.round(daylight % 60)} min`],
    ['Solar noon', `${fmtTime(day.noon)} · sun ${day.maxElevation.toFixed(1)}° high`],
    ['Noon shadows', `fence ${(2.4 / noonTan).toFixed(1)} m · house ridge ${(8.4 / noonTan).toFixed(1)} m`],
  ];
  const nowFacts: [string, string][] = [
    ['Sun height', up ? `${sun.elevation.toFixed(1)}°` : 'below the horizon'],
    ['Direction', `${compass(sun.azimuth)} ${Math.round(sun.azimuth)}° · plan ${planSide(sun.azimuth)}`],
    ['1 m post shadow', up ? `${(1 / Math.tan(rad(sun.elevation))).toFixed(1)} m` : '-'],
  ];
  const toggle = (key: keyof typeof show, label: string) => (
    <label className="flex cursor-pointer items-center gap-2 py-0.5">
      <input type="checkbox" checked={show[key]} onChange={e => setShow(s => ({ ...s, [key]: e.target.checked }))} />
      {label}
    </label>
  );
  const facts2 = (rows: [string, string][]) => (
    <table className="w-full border-collapse text-sm tabular-nums">
      <tbody>
        {rows.map(([k, v]) => (
          <tr key={k} className="border-b border-stone-100">
            <td className="w-2/5 py-1 align-top text-stone-500">{k}</td><td className="py-1">{v}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
  const heading = 'mb-1.5 mt-4 text-xs font-semibold uppercase tracking-wide text-stone-500';
  const viewBtn = (active: boolean) =>
    `cursor-pointer rounded-md! border! px-2! py-1! text-sm! ${active ? 'border-stone-800! bg-stone-800! text-white!' : 'border-stone-300! bg-stone-100! text-stone-800!'}`;

  return (
    <div className="fixed inset-0 grid grid-cols-[minmax(0,1fr)_380px] bg-[#fbf9f5] text-stone-800">
      <div className="relative min-w-0 overflow-hidden bg-[#e9e4da]">
        <canvas ref={mapRef} className="absolute inset-0 h-full w-full cursor-crosshair"
          onMouseMove={hover} onMouseLeave={() => setTip(null)} />
        {tip && (
          <div className="pointer-events-none absolute rounded-md bg-stone-900/90 px-2.5 py-1.5 text-xs whitespace-nowrap text-white"
            style={{ left: tip.x, top: tip.y }}>
            {tip.text.map(t => <div key={t}>{t}</div>)}
          </div>
        )}
      </div>
      <aside className="overflow-y-auto border-l border-stone-200 bg-white p-4 text-sm">
        <div className="flex items-baseline justify-between">
          <h1 className="m-0! text-lg! font-bold">Sun over the plot</h1>
          <Link to="/" className="text-sm">Home</Link>
        </div>
        <p className="mb-3 text-xs text-stone-500">Local time UTC+5 · plan turned 17° from true north</p>

        <SunTimeControls date={date} minutes={minutes} onDate={setDate} onMinutes={setMinutes}
          playing={playing} onPlaying={setPlaying} />

        <div className={heading}>Show</div>
        {toggle('shadows', 'Shadows now')}
        {toggle('hours', 'Sun-hours map for the day')}
        {toggle('planned', 'Include planned trees & greenhouse')}
        {toggle('paths', 'Sun paths (longest / shortest day)')}
        <div className="mt-2 flex gap-2">
          <button type="button" className={viewBtn(!trueNorth)} onClick={() => setTrueNorth(false)}>Plan view</button>
          <button type="button" className={viewBtn(trueNorth)} onClick={() => setTrueNorth(true)}>True north up</button>
        </div>
        {show.hours && (
          <div className="mt-2">
            <div className="h-2.5 rounded-full" style={{ background: HOURS_GRADIENT }} />
            <div className="flex justify-between text-xs text-stone-500">
              <span>0 h</span><span>3</span><span>6</span><span>9</span><span>12+ h direct sun</span>
            </div>
          </div>
        )}

        <div className={heading}>This day</div>
        {facts2(facts)}
        <canvas ref={chartRef} className="mt-1 block h-[150px] w-full" />

        <div className={heading}>Right now</div>
        {facts2(nowFacts)}

        <p className="mt-4 text-xs text-stone-500">
          Shadows come from the house (ridge 8.4 m, eaves 5.4 m), the 2.4 m fence and the workshop, plus the
          planned trees and greenhouse when ticked. Neighbours' houses and trees are not included. Hover the
          map for the sun hours at any spot. The same sun drives the 3D scene: Alt + ` and type <b>sun</b>.
        </p>
      </aside>
    </div>
  );
}
