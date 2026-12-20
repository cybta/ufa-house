// src/HouseScene.tsx
import { useState, useEffect, useCallback } from "react";
import { Canvas } from "@react-three/fiber";
import { Physics } from "@react-three/cannon";
import { PointerLockControls } from "@react-three/drei";

import { PhysicsObject } from "./components/3DObject";
import { Player } from "./components/Player";
import { InteractableObject } from "./components/InteractableModel";
import InterActionPopup from "./components/popups";
import { GlowStrip } from "./components/GlowStrip";
import { MeasureTool, type MeasureReading } from "./components/MeasureTool";
import { MeasureHud } from "./components/MeasureHud";
import { SceneLighting } from "./components/SceneLighting";
import { PostEffects } from "./components/PostEffects";
import { FloorVariant, type FloorTone } from "./components/FloorVariant";
import { WallPainter } from "./components/WallPainter";
import { WallMaterialMenu } from "./components/WallMaterialMenu";
import { WallUsagePanel } from "./components/WallUsagePanel";
import { applyFinish, finishOf } from "./materials/wallFinishes";
import { usePersistentState } from "./utils/persistentState";
import {
  fixedModels,
  furnitureModels,
  glowStrips,
  interactiveModels,
  lightingPresets,
  type TimeOfDay,
} from "./data";

// import { Debug } from '@react-three/cannon'; // Import this

function HouseScene() {
  const [isFurnitureHidden, setFurnitureHidden] = useState(false);
  const [showOverlay, setShowOverlay] = useState(false);
  const [canvasEl, setCanvasEl] = useState<HTMLCanvasElement | null>(null);
  const [timeOfDay, setTimeOfDay] = useState<TimeOfDay>("day");
  const [isMeasuring, setMeasuring] = useState(false);
  const [showWallUsage, setShowWallUsage] = useState(false);
  const [measureReading, setMeasureReading] = useState<MeasureReading>({
    step: "first",
    result: null,
  });
  // Saved in the browser, like the wall finishes
  const [floorTone, setFloorTone] = usePersistentState<FloorTone>(
    "floorTone",
    "dark",
    ["dark", "light"]
  );
  // Wall at the crosshair, and the wall whose finish menu is open
  const [aimedWall, setAimedWall] = useState<string | null>(null);
  const [menuWall, setMenuWall] = useState<string | null>(null);
  const lighting = lightingPresets[timeOfDay];

  const toggleTimeOfDay = () =>
    setTimeOfDay((prev) => (prev === "day" ? "night" : "day"));
  const toggleFloorTone = () =>
    setFloorTone((prev) => (prev === "dark" ? "light" : "dark"));

  const openWallMenu = useCallback((wall: string) => {
    setMenuWall(wall);
    document.exitPointerLock(); // free the mouse for the menu
  }, []);
  const closeWallMenu = useCallback(() => setMenuWall(null), []);
  const chooseWallFinish = useCallback(
    (finishId: string) => {
      if (menuWall) applyFinish(menuWall, finishId);
      setMenuWall(null);
      canvasEl?.requestPointerLock(); // straight back to looking around
    },
    [menuWall, canvasEl]
  );

  useEffect(() => {
    // Match the typed letter (any Latin layout) or the physical key (non-Latin layouts)
    const isKey = (event: KeyboardEvent, letter: string) =>
      event.key.toLowerCase() === letter ||
      event.code === `Key${letter.toUpperCase()}`;

    const handleKeyDown = (event: KeyboardEvent) => {
      if (isKey(event, "h")) {
        setFurnitureHidden((prev) => !prev);
      }
      if (isKey(event, "t") || isKey(event, "n")) {
        setTimeOfDay((prev) => (prev === "day" ? "night" : "day"));
      }
      if (isKey(event, "m")) {
        setMeasuring((prev) => !prev);
      }
      if (isKey(event, "l")) {
        setShowWallUsage((prev) => !prev);
      }
      if (isKey(event, "f")) {
        setFloorTone((prev) => (prev === "dark" ? "light" : "dark"));
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => {
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [setFloorTone]);

  return (
    <div style={{ width: "100vw", height: "100vh" }}>
      <button
        onClick={toggleTimeOfDay}
        style={{
          position: "absolute",
          zIndex: 10,
          top: "1rem",
          right: "1rem",
          padding: "0.5rem 1rem",
          borderRadius: "8px",
          background: timeOfDay === "day" ? "#1e2a4a" : "#fff4d6",
          color: timeOfDay === "day" ? "white" : "#1e2a4a",
          cursor: "pointer",
        }}
      >
        {timeOfDay === "day" ? "🌙 Night (T)" : "☀️ Day (T)"}
      </button>
      <button
        onClick={toggleFloorTone}
        style={{
          position: "absolute",
          zIndex: 10,
          top: "3.75rem",
          right: "1rem",
          padding: "0.5rem 1rem",
          borderRadius: "8px",
          background: floorTone === "dark" ? "#a8764f" : "#4a2c1d",
          color: "white",
          cursor: "pointer",
        }}
      >
        {floorTone === "dark" ? "Light floor (F)" : "Dark floor (F)"}
      </button>
      <button
        onClick={() => setMeasuring((prev) => !prev)}
        style={{
          position: "absolute",
          zIndex: 10,
          top: "6.5rem",
          right: "1rem",
          padding: "0.5rem 1rem",
          borderRadius: "8px",
          background: isMeasuring ? "#ffcc00" : "#2b2b2b",
          color: isMeasuring ? "#1e1e1e" : "white",
          cursor: "pointer",
        }}
      >
        {isMeasuring ? "📏 Stop measuring (M)" : "📏 Measure (M)"}
      </button>
      <button
        onClick={() => setShowWallUsage((prev) => !prev)}
        style={{
          position: "absolute",
          zIndex: 10,
          top: "9.25rem",
          right: "1rem",
          padding: "0.5rem 1rem",
          borderRadius: "8px",
          background: showWallUsage ? "#e8e2d6" : "#2b2b2b",
          color: showWallUsage ? "#1e1e1e" : "white",
          cursor: "pointer",
        }}
      >
        🧮 Wall materials (L)
      </button>
      {aimedWall && !menuWall && !isMeasuring && !showOverlay && (
        <div style={wallHintStyle}>Press [E] to change this wall</div>
      )}
      {menuWall && (
        <WallMaterialMenu
          wall={menuWall}
          current={finishOf(menuWall)}
          onSelect={chooseWallFinish}
          onClose={closeWallMenu}
        />
      )}
      {isMeasuring && <MeasureHud reading={measureReading} />}
      {showWallUsage && <WallUsagePanel />}
      {showOverlay && (
        <div
          style={{
            position: "absolute",
            zIndex: 10,
            top: "50%",
            left: "50%",
            transform: "translate(-50%, -50%)",
            background: "white",
            padding: "2rem",
            borderRadius: "10px",
            boxShadow: "0 0 20px rgba(0,0,0,0.5)",
          }}
        >
          <InterActionPopup
            room="desk"
            setShowOverlay={setShowOverlay}
            canvasEl={canvasEl}
          />
        </div>
      )}
      <Canvas
        shadows
        dpr={[1, 2]}
        camera={{ fov: 60, position: [0, 5, 10] }}
        gl={{
          // The EffectComposer does its own MSAA, so canvas AA would only cost FPS
          antialias: false,
          powerPreference: "high-performance",
        }}
        onCreated={({ gl }) => setCanvasEl(gl.domElement)}
      >
        {/* Day/night values live in data/lightingPresets.ts */}
        <SceneLighting lighting={lighting} />
        <FloorVariant tone={floorTone} />

        <Physics
          gravity={[0, -9.7, 0]}
          tolerance={0.001}
          iterations={20}
          defaultContactMaterial={{
            friction: 0,
            restitution: 0,
            contactEquationStiffness: 1e6,
            contactEquationRelaxation: 2,
          }}
        >
          <Player />

          {fixedModels.map((model, index) => (
            <PhysicsObject
              key={`fixed-${index}`}
              url={model.model}
              position={model.position}
              rotation={model.rotation || [0, 0, 0]}
              surfaces={model.surfaces}
              nodeOffsets={model.nodeOffsets}
            />
          ))}

          {interactiveModels.map((model, index) => (
            <InteractableObject
              key={`inter-${index}`}
              url={model.model}
              position={model.position}
              rotation={model.rotation}
              onInteract={() => {
                setShowOverlay(true);
              }}
            />
          ))}

          {!isFurnitureHidden &&
            furnitureModels.map((model, index) => (
              <PhysicsObject
                key={`furn-${index}`}
                url={model.model}
                indoorReflections={model.name === "bathroomShower" && timeOfDay === "day"}
                position={model.position}
                rotation={model.rotation || [0, 0, 0]}
              />
            ))}

          {!isFurnitureHidden &&
            glowStrips.map((strip, index) => (
              <GlowStrip
                key={`glow-${index}`}
                position={strip.position}
                length={strip.length}
                rotation={strip.rotation}
              />
            ))}
        </Physics>

        <PointerLockControls />
        <WallPainter
          enabled={!menuWall && !isMeasuring && !showOverlay}
          onAim={setAimedWall}
          onOpen={openWallMenu}
        />
        {isMeasuring && <MeasureTool onReading={setMeasureReading} />}

        <PostEffects lighting={lighting} />
      </Canvas>
    </div>
  );
}

const wallHintStyle: React.CSSProperties = {
  position: "absolute",
  zIndex: 10,
  bottom: "1rem",
  left: "50%",
  transform: "translateX(-50%)",
  padding: "0.5rem 1rem",
  borderRadius: "8px",
  background: "rgba(0,0,0,0.7)",
  color: "white",
  fontFamily: "sans-serif",
  pointerEvents: "none",
};

export default HouseScene;
