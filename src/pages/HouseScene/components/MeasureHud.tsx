import { formatCm } from '../utils/measure';
import type { MeasureReading } from './MeasureTool';

// Crosshair and readout while the measure tool is on (M)
export const MeasureHud = ({ reading }: { reading: MeasureReading }) => {
  const { step, result } = reading;
  const live = step === 'second';

  return (
    <>
      {/* Measurements are taken at the screen centre */}
      <div style={crosshairStyle} />
      <div style={panelStyle}>
        {result ? (
          <>
            <div style={{ opacity: 0.75, fontSize: '13px' }}>
              {result.kind === 'parallel'
                ? 'Wall to wall'
                : `From the first surface · surfaces at ${result.angleDeg.toFixed(0)}°`}
              {live ? ' (aiming)' : ''}
            </div>
            <div
              style={{
                fontSize: '28px',
                fontWeight: 700,
                color: result.kind === 'parallel' ? '#34c759' : '#ffcc00',
              }}
            >
              {formatCm(result.distance)}
            </div>
            <div style={{ opacity: 0.75, fontSize: '13px' }}>
              between the points {formatCm(result.direct)}
            </div>
          </>
        ) : (
          <div>
            {step === 'first'
              ? 'Measure: aim at a wall or surface and click'
              : 'Aim at the second surface…'}
          </div>
        )}
        <div style={{ opacity: 0.55, fontSize: '12px', marginTop: '0.35rem' }}>
          {step === 'second'
            ? 'Click to fix the second point'
            : step === 'done'
              ? 'Click to measure again'
              : 'Then click a second surface'}
          {' · Backspace clears · M to exit'}
        </div>
      </div>
    </>
  );
};

const crosshairStyle: React.CSSProperties = {
  position: 'absolute',
  zIndex: 10,
  top: '50%',
  left: '50%',
  width: '14px',
  height: '14px',
  transform: 'translate(-50%, -50%)',
  border: '2px solid #ffcc00',
  borderRadius: '50%',
  pointerEvents: 'none',
};

const panelStyle: React.CSSProperties = {
  position: 'absolute',
  zIndex: 10,
  bottom: '1rem',
  left: '50%',
  transform: 'translateX(-50%)',
  padding: '0.6rem 1.2rem',
  borderRadius: '10px',
  background: 'rgba(0,0,0,0.75)',
  color: 'white',
  fontFamily: 'sans-serif',
  textAlign: 'center',
  pointerEvents: 'none',
  minWidth: '260px',
};
