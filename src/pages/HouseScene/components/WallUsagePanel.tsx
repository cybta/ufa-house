import { wallFinishes } from '../data/wallMaterials';
import { finishUsage, useWallsVersion } from '../materials/wallUsage';

// How many m2 of wall each finish covers right now (toggle with L).
// Net areas: openings are holes in the model. Bathrooms aren't included
// (their walls are tiled, not part of the wall finishes).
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
          {rows.map(({ finish, use }) => (
            <tr key={finish.id}>
              <td style={cellLeft}>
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
  pointerEvents: 'none',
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
