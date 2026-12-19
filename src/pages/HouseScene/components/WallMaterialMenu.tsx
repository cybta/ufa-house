import { useEffect } from 'react';
import { wallFinishes, type WallFinish } from '../data/wallMaterials';
import { finishUsage, wallArea } from '../materials/wallUsage';

interface WallMaterialMenuProps {
  wall: string;
  current: string;
  onSelect: (finishId: string) => void;
  onClose: () => void;
}

// Pick with the mouse or keys 1-9 / 0; Esc closes without changing
export const WallMaterialMenu = ({ wall, current, onSelect, onClose }: WallMaterialMenuProps) => {
  const usage = finishUsage();
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
      const digit = Number(event.key);
      if (event.key.length === 1 && Number.isInteger(digit)) {
        const finish = wallFinishes[digit === 0 ? 9 : digit - 1];
        if (finish) onSelect(finish.id);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onSelect, onClose]);

  return (
    <div
      style={panelStyle}
      // Clicks here must not reach the canvas' pointer lock
      onClick={(e) => e.stopPropagation()}
      onMouseDown={(e) => e.stopPropagation()}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.75rem' }}>
        <span style={{ fontWeight: 600 }}>Wall finish</span>
        <span style={{ opacity: 0.7 }}>This wall: {wallArea(wall).toFixed(1)} m²</span>
      </div>
      <div style={gridStyle}>
        {wallFinishes.map((finish, i) => (
          <button
            key={finish.id}
            onClick={() => onSelect(finish.id)}
            style={{
              ...itemStyle,
              outline: finish.id === current ? '2px solid #ffcc00' : 'none',
            }}
          >
            <span style={{ ...swatchStyle, ...swatch(finish) }} />
            <span style={{ flex: 1 }}>
              <span style={{ opacity: 0.6 }}>{i < 10 ? `${(i + 1) % 10} ` : ''}</span>
              {finish.name}
            </span>
            {/* m2 of walls already using this finish */}
            <span style={{ opacity: 0.55, fontSize: '12px' }}>{inUse(usage.get(finish.id))}</span>
          </button>
        ))}
      </div>
      <div style={{ opacity: 0.6, fontSize: '12px', marginTop: '0.75rem' }}>
        Click or press a number · Esc to close
      </div>
    </div>
  );
};

const inUse = (u?: { inside: number; facade: number }) => {
  const total = u ? u.inside + u.facade : 0;
  return total > 0.05 ? `${total.toFixed(1)} m²` : '';
};

const swatch = (finish: WallFinish): React.CSSProperties => {
  if (finish.map) {
    return {
      backgroundImage: `url(${finish.map})`,
      backgroundSize: 'cover',
      backgroundColor: finish.color,
      backgroundBlendMode: finish.color ? 'multiply' : undefined,
    };
  }
  if (finish.color) return { background: finish.color };
  // "Original": the house model's own look
  return { background: 'repeating-linear-gradient(45deg, #ddd 0 6px, #bbb 6px 12px)' };
};

const panelStyle: React.CSSProperties = {
  position: 'absolute',
  zIndex: 20,
  top: '50%',
  left: '50%',
  transform: 'translate(-50%, -50%)',
  padding: '1.25rem',
  borderRadius: '12px',
  background: 'rgba(20, 20, 24, 0.92)',
  color: 'white',
  fontFamily: 'sans-serif',
  minWidth: '320px',
  boxShadow: '0 10px 40px rgba(0,0,0,0.5)',
};

const gridStyle: React.CSSProperties = {
  display: 'grid',
  gridTemplateColumns: 'repeat(2, minmax(150px, 1fr))',
  gap: '0.5rem',
};

const itemStyle: React.CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '0.6rem',
  padding: '0.5rem 0.6rem',
  borderRadius: '8px',
  border: 'none',
  background: 'rgba(255,255,255,0.08)',
  color: 'white',
  cursor: 'pointer',
  textAlign: 'left',
  fontSize: '14px',
};

const swatchStyle: React.CSSProperties = {
  width: '28px',
  height: '28px',
  borderRadius: '6px',
  flexShrink: 0,
  border: '1px solid rgba(255,255,255,0.3)',
};
