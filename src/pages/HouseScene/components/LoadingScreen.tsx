import { Component, type ReactNode } from 'react';
import { useProgress } from '@react-three/drei';
import './loading.css';

function LoadFailure() {
  return (
    <div className="house-loading" role="alert">
      <p>The house couldn’t finish loading.</p>
      <button onClick={() => window.location.reload()}>Try again</button>
    </div>
  );
}

// Model failures reach the React boundary. Standalone texture failures
// are reported separately by the Three.js loading manager.
export class SceneBoundary extends Component<{ children: ReactNode }> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    return this.state.failed ? <LoadFailure /> : this.props.children;
  }
}

function LoadStatus() {
  const { active, loaded, total, errors } = useProgress();
  if (errors.length) return <LoadFailure />;
  return (
    <>
      <svg width="112" height="70" viewBox="0 0 112 70" fill="none"
        stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" aria-hidden="true">
        <path d="M2 61H110M12 61V31L43 8L74 31V61M7 35L43 8L79 35M74 32H99V61M67 26H102V32H74" />
        <path d="M25 61V37H59V61M42 37V61M82 61V40H92V61M25 44H59" />
      </svg>
      <h1>Ufa House</h1>
      <div className="house-loading-line" />
      <p role="status">
        {active ? 'Loading the house' : total ? 'Preparing the view' : 'Opening the house'}
        {active && <span aria-hidden="true"> {loaded} / {total}</span>}
      </p>
    </>
  );
}

export function LoadingScreen({ ready }: { ready: boolean }) {
  // Fade a solid cover over the first finished frame without tracking later loads.
  return (
    <div className="house-loading" data-ready={ready} aria-hidden={ready}>
      {!ready && <LoadStatus />}
    </div>
  );
}
