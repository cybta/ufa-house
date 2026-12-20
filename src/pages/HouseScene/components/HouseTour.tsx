import { useLayoutEffect, useRef } from 'react';
import { useFrame, useThree } from '@react-three/fiber';
import { PerspectiveCamera, Vector3 } from 'three';
import { recordingSize, secondsOf, type Shot } from '../data/tour';

export type TourMode = 'preview' | 'record';

function recordCanvas(canvas: HTMLCanvasElement, onError: Props['onError'], onVideo: Props['onVideo']) {
  const stream = canvas.captureStream(30);
  const release = () => stream.getTracks().forEach(track => track.stop());
  try {
    // MP4 (H.264) where the browser can record it (Chrome, Edge, Safari); WebM otherwise.
    const mimeType = ['video/mp4;codecs=avc1.640028', 'video/mp4;codecs=avc1', 'video/mp4',
      'video/webm;codecs=vp9', 'video/webm;codecs=vp8', 'video/webm']
      .find(type => MediaRecorder.isTypeSupported(type));
    const recorder = new MediaRecorder(stream, { mimeType, videoBitsPerSecond: 20_000_000 });
    const chunks: Blob[] = [];
    recorder.ondataavailable = ({ data }) => {
      if (data.size) chunks.push(data);
    };
    recorder.onerror = () => onError('Recording interrupted. Try Chrome or Edge.');
    recorder.onstop = () => {
      release();
      if (!chunks.length) {
        onError('No video was captured. Try recording in Chrome or Edge.');
        return;
      }
      const type = recorder.mimeType || chunks[0].type;
      onVideo(new Blob(chunks, { type }));
    };
    recorder.start(1000);
    return () => {
      if (recorder.state !== 'inactive') recorder.stop();
    };
  } catch (error) {
    release();
    throw error;
  }
}

interface Props {
  mode: TourMode;
  shots: Shot[];
  onFinish: () => void;
  onError: (message: string) => void;
  onVideo: (video: Blob) => void;
}

export function HouseTour({ mode, shots, onFinish, onError, onVideo }: Props) {
  const { camera, gl } = useThree();
  const elapsed = useRef(0);
  const focus = useRef(new Vector3());
  const stop = useRef<(() => void) | null>(null);

  useLayoutEffect(() => {
    const orientation = camera.quaternion.clone();
    const position = camera.position.clone();
    const fov = camera instanceof PerspectiveCamera ? camera.fov : null;
    return () => {
      stop.current?.();
      stop.current = null;
      camera.position.copy(position);
      camera.quaternion.copy(orientation);
      if (camera instanceof PerspectiveCamera && fov !== null) {
        camera.fov = fov;
        camera.updateProjectionMatrix();
      }
    };
  }, [camera]);

  useFrame((_, delta) => {
    // ResizeObserver updates the drawing buffer asynchronously on entering record mode.
    if (mode === 'record' && !stop.current &&
        (gl.domElement.width !== recordingSize.width || gl.domElement.height !== recordingSize.height)) return;
    if (elapsed.current > secondsOf(shots)) {
      onFinish();
      return;
    }
    let time = elapsed.current;
    for (const shot of shots) {
      if (time > shot.seconds) {
        time -= shot.seconds;
        continue;
      }
      shot.pose(time / shot.seconds, camera.position, focus.current);
      camera.lookAt(focus.current);
      if (camera instanceof PerspectiveCamera) camera.setFocalLength(shot.focalLength ?? 18);
      break;
    }
    // Start on the first rendered tour frame, after suspended assets have loaded.
    if (mode === 'record' && !stop.current) {
      try {
        stop.current = recordCanvas(gl.domElement, onError, onVideo);
      } catch {
        onError('Video recording unavailable. Use V to preview or try Chrome or Edge.');
        return;
      }
    }
    elapsed.current += Math.min(delta, 0.1);
  });

  return null;
}
