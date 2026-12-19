export type GlowStripRotation = 0 | 90 | -90 | 180 | -180;

interface GlowStripProps {
  position: [number, number, number];
  // Length in meters (default 60cm)
  length?: number;
  // Rotation around the vertical (Y) axis, in degrees
  rotation?: GlowStripRotation;
  color?: string;
  intensity?: number;
  // Strength of the light the strip casts on its surroundings
  lightIntensity?: number;
}

// Strip cross-section: 1.5cm wide, 8mm thick
const WIDTH = 0.015;
const THICKNESS = 0.008;

export const GlowStrip = ({
  position,
  length = 0.6,
  rotation = 0,
  color = '#fff4e0',
  intensity = 5,
  lightIntensity = 0.0002,
}: GlowStripProps) => {
  return (
    <group position={position} rotation={[0, (rotation * Math.PI) / 180, 0]}>
      {/* Emissive above the Bloom threshold (4) with toneMapped off is what the Bloom pass picks up */}
      <mesh>
        <boxGeometry args={[length, THICKNESS, WIDTH]} />
        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={intensity}
          toneMapped={false}
        />
      </mesh>

      {/* Casts the strip's light onto nearby surfaces */}
      <pointLight
        position={[0, 0.05, 0]}
        color={color}
        intensity={lightIntensity}
        distance={2.5}
        decay={2}
      />
    </group>
  );
};
