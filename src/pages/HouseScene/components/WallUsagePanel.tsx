import { useEffect } from 'react';
import { wallFinishes } from '../data/wallMaterials';
import { finishUsage, useWallsVersion } from '../materials/wallUsage';
import { highlightedFinish, highlightFinish, resetToDefaults } from '../materials/wallFinishes';

// How many m2 of wall each finish covers right now (toggle with Shift+L).
// Net areas: openings are holes in the model. Bathrooms aren't included
// (their walls are tiled, not part of the wall finishes).
// Number keys (or a click) highlight every wall with that finish; 0 clears.
export const WallUsagePanel = () => {
  useWallsVersion(); // refresh whenever a wall changes
  const usage = finishUsage();
  const rows = wallFinishes
    .map((f) => ({ finish: f, use: usage.get(f.id) }))
    .filter((r) => r.use && r.use.inside + r.use.facade > 0.01);
  const total = rows.reduce(
    (t, r) => ({ inside: t.inside + r.use!.inside, facade: t.facade + r.use!.facade }),
    { inside: 0, facade: 0 }
  );
  const lit = highlightedFinish();
  const ids = rows.map((r) => r.finish.id).join(',');

  const toggle = (id: string) => highlightFinish(highlightedFinish() === id ? null : id);
  useEffect(() => {
    const order = ids.split(',');
    const onKey = (event: KeyboardEvent) => {
      const n = /^Digit(\d)$/.exec(event.code)?.[1];
      if (n === undefined || event.altKey || event.ctrlKey || event.metaKey) return;
      if (n === '0') highlightFinish(null);
      else if (order[Number(n) - 1]) toggle(order[Number(n) - 1]);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [ids]);
  useEffect(() => () => highlightFinish(null), []); // clear when the panel closes

  return (
    <div style={panelStyle}>
      <div style={{ fontWeight: 600, marginBottom: '0.5rem' }}>Wall materials</div>
      <table style={{ borderCollapse: 'collapse', width: '100%' }}>
        <thead>
          <tr style={{ opacity: 0.65, fontSize: '12px' }}>
            <th style={cellLeft}>Finish</th>
            <th style={cell}>Inside</th>
            <th style={cell}>Facade</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(({ finish, use }, i) => (
            <tr key={finish.id} onClick={() => toggle(finish.id)} title="Highlight these walls"
              style={{ cursor: 'pointer', background: lit === finish.id ? 'rgba(255,61,245,0.35)' : undefined }}>
              <td style={cellLeft}>
                <span style={keyStyle}>{i + 1}</span>
                <span style={{ ...swatchStyle, background: swatchOf(finish.color, finish.map) }} />
                {finish.name}
              </td>
              <td style={cell}>{m2(use!.inside)}</td>
              <td style={cell}>{m2(use!.facade)}</td>
            </tr>
          ))}
          <tr style={{ borderTop: '1px solid rgba(255,255,255,0.25)', fontWeight: 600 }}>
            <td style={cellLeft}>Total</td>
            <td style={cell}>{m2(total.inside)}</td>
            <td style={cell}>{m2(total.facade)}</td>
          </tr>
        </tbody>
      </table>
      <div style={{ opacity: 0.55, fontSize: '11px', marginTop: '0.5rem' }}>
        Net wall area, bathrooms excluded. Add a cutting allowance when buying.
      </div>
      <div style={{ opacity: 0.75, fontSize: '11px', marginTop: '0.35rem' }}>
        Press 1-{rows.length} to highlight where a finish is used (seen through walls), 0 to clear.
      </div>
      <button type="button" style={resetStyle} onClick={() => {
        if (window.confirm('Put every wall back to the default finishes?')) resetToDefaults();
      }}>
        Reset to default
      </button>
    </div>
  );
};

const m2 = (v: number) => (v > 0.005 ? `${v.toFixed(1)} m²` : '–');

const swatchOf = (color?: string, map?: string) =>
  map ? `center / cover url(${map})` : (color ?? 'repeating-linear-gradient(45deg, #ddd 0 4px, #bbb 4px 8px)');

const panelStyle: React.CSSProperties = {
  position: 'absolute',
  zIndex: 10,
  top: '1rem',
  left: '1rem',
  padding: '0.9rem 1rem',
  borderRadius: '10px',
  background: 'rgba(20, 20, 24, 0.85)',
  color: 'white',
  fontFamily: 'sans-serif',
  fontSize: '13px',
  minWidth: '280px',
};

const keyStyle: React.CSSProperties = {
  display: 'inline-block', width: '16px', marginRight: '6px', opacity: 0.6, fontFamily: 'monospace',
};

const resetStyle: React.CSSProperties = {
  marginTop: '0.6rem', padding: '4px 10px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.3)',
  background: 'rgba(255,255,255,0.1)', color: 'white', fontSize: '12px', cursor: 'pointer',
};

const cell: React.CSSProperties = { textAlign: 'right', padding: '3px 0 3px 12px', whiteSpace: 'nowrap' };
const cellLeft: React.CSSProperties = { textAlign: 'left', padding: '3px 0', whiteSpace: 'nowrap' };

const swatchStyle: React.CSSProperties = {
  display: 'inline-block',
  width: '12px',
  height: '12px',
  borderRadius: '3px',
  marginRight: '6px',
  verticalAlign: '-1px',
  border: '1px solid rgba(255,255,255,0.3)',
};
