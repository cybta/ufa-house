// src/HouseScene.tsx
import { Suspense, useState, useEffect, useCallback, useMemo, useRef } from "react";
import { Canvas } from "@react-three/fiber";
import { Physics } from "@react-three/cannon";
import { PointerLockControls } from "@react-three/drei";

import { PhysicsObject } from "./components/3DObject";
import { ToolConsole, type Tool } from "./components/ToolConsole";
import { Player } from "./components/Player";
import { Doors } from "./components/Doors";
import { Windows } from "./components/Windows";
import { LoadingScreen, SceneBoundary } from "./components/LoadingScreen";
import { VanityMirror } from "./components/VanityMirror";
import { EntranceWall, type EntranceFinish } from "./components/EntranceWall";
import { HouseTour, type TourMode } from "./components/HouseTour";
import { recordingSize, secondsOf, tour } from "./data/tour";
import { roomTours } from "./data/roomTours";
import { sunLighting } from "./data/sunLighting";
import { SunPanel } from "./components/SunPanel";
import { useSunClock } from "./utils/useSunClock";
import { sunAt } from "../../lib/sun/solar";
import { InteractableObject } from "./components/InteractableModel";
import InterActionPopup from "./components/popups";
import { GlowStrip } from "./components/GlowStrip";
import { MeasureTool, type MeasureReading } from "./components/MeasureTool";
import { MeasureHud } from "./components/MeasureHud";
import { SceneLighting } from "./components/SceneLighting";
import { OpenSpaceLights } from "./components/lights/OpenSpaceLights";
import { PostEffects } from "./components/PostEffects";
import { FloorVariant, type FloorTone } from "./components/FloorVariant";
import { EntranceFloor } from "./components/EntranceFloor";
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
} from "./data";

// import { Debug } from '@react-three/cannon'; // Import this

function HouseScene() {
  const [ready, setReady] = useState(false);
  const [isFurnitureHidden, setFurnitureHidden] = useState(false);
  const [showOverlay, setShowOverlay] = useState(false);
  const [canvasEl, setCanvasEl] = useState<HTMLCanvasElement | null>(null);
  const [consoleOpen, setConsoleOpen] = useState(false);
  const [lightsOn, setLightsOn] = useState(true);
  const [tool, setTool] = useState<Tool | null>(null);
  const [isMeasuring, setMeasuring] = useState(false);
  const [showWallUsage, setShowWallUsage] = useState(false);
  const [entranceFinish, setEntranceFinish] = usePersistentState<EntranceFinish>(
    "entranceFinish", "mirror", ["mirror", "print"]
  );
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
  const [doorHint, setDoorHint] = useState<string | null>(null);
  const [menuWall, setMenuWall] = useState<string | null>(null);
  // Daylight by default; the "sun" tool uses the real sun for a date and time
  const sunClock = useSunClock();
  const realSun = tool === "sun";
  const lighting = useMemo(
    () => (realSun ? sunLighting(sunAt(sunClock.date, sunClock.minutes)) : lightingPresets.day),
    [realSun, sunClock.date, sunClock.minutes]
  );
  const [tourMode, setTourMode] = useState<TourMode | null>(null);
  // Tours and live tools sample the scene even if the player is still.
  const continuous = !ready || !!tourMode || isMeasuring || tool === "wallpapers" || realSun;
  const recording = tourMode === "record";
  // "house" plays the full tour; otherwise a single-room fly-in.
  const [tourRoom, setTourRoom] = useState("house");
  const room = roomTours.find((r) => r.id === tourRoom);
  const tourShots = useMemo(() => (room ? [room.shot] : tour), [room]);
  const [previewScale, setPreviewScale] = useState(1);
  useEffect(() => {
    if (!recording) return;
    const fit = () => setPreviewScale(Math.min(
      window.innerWidth / recordingSize.width, window.innerHeight / recordingSize.height
    ));
    fit();
    window.addEventListener("resize", fit);
    return () => window.removeEventListener("resize", fit);
  }, [recording]);
  const [tourError, setTourError] = useState("");
  const [video, setVideo] = useState<{ blob: Blob; name: string } | null>(null);
  const videoName = room ? `${room.id}-fly-in` : "house-tour";
  const saveVideo = useCallback((blob: Blob) => setVideo({ blob, name: videoName }), [videoName]);
  const finishTour = useCallback(() => setTourMode(null), []);
  const tourFailed = useCallback((message: string) => {
    setTourError(message);
    setTourMode(null);
  }, []);
  const startTour = useCallback((mode: TourMode) => {
    if (!canvasEl || menuWall || showOverlay) return;
    document.exitPointerLock();
    setTourError("");
    setMeasuring(false);
    setShowWallUsage(false);
    setTourMode(mode);
  }, [canvasEl, menuWall, showOverlay]);

  const selectTool = (next: Tool | null) => {
    setTool(next);
    setConsoleOpen(false);
    setMeasuring(false);
    setShowWallUsage(false);
    setMenuWall(null);
    setAimedWall(null);
  };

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
      if (!ready) return;
      if (event.altKey && (event.code === "Backquote" || event.key === "`")) {
        event.preventDefault();
        if (!event.repeat && !tourMode && !showOverlay) {
          document.exitPointerLock();
          setMenuWall(null);
          setConsoleOpen(true);
        }
        return;
      }
      if (consoleOpen || event.repeat || event.ctrlKey || event.metaKey || event.altKey) return;
      if (isKey(event, "l")) {
        if (event.target instanceof HTMLElement &&
            (event.target.isContentEditable || event.target.matches("input, textarea, select"))) return;
        if (!event.shiftKey) setLightsOn((prev) => !prev);
        else if (!tourMode && tool === "wallpapers") setShowWallUsage((prev) => !prev);
        return;
      }
      if (tourMode) {
        if (event.key === "Escape" || isKey(event, "v") || isKey(event, "r")) finishTour();
        return;
      }
      if (tool === "video" && isKey(event, "v")) startTour("preview");
      if (tool === "video" && isKey(event, "r")) startTour("record");
      if (isKey(event, "h")) {
        setFurnitureHidden((prev) => !prev);
      }
      if (tool === "measure" && isKey(event, "m")) {
        setMeasuring((prev) => !prev);
      }
      if (tool === "wallpapers" && isKey(event, "f")) {
        setFloorTone((prev) => (prev === "dark" ? "light" : "dark"));
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => {
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [ready, setFloorTone, tourMode, startTour, finishTour, tool, consoleOpen, showOverlay]);

  return (
    <div style={{ width: "100vw", height: "100vh", overflow: "hidden", position: "relative" }}>
      {consoleOpen && (
        <ToolConsole onSelect={selectTool} onClose={() => setConsoleOpen(false)} />
      )}
      <div hidden={!ready || !!tourMode}>
        {doorHint && <div style={wallHintStyle}>{doorHint}</div>}
        <div style={{ position: "absolute", zIndex: 10, top: "1rem", right: "1rem",
          display: "grid", gap: "0.5rem", justifyItems: "end" }}>
          {tool === "wallpapers" && (
            <>
              <button style={tourButtonStyle}
                onClick={() => setEntranceFinish(prev => prev === "mirror" ? "print" : "mirror")}>
                {entranceFinish === "mirror" ? "Show entrance print" : "Show entrance mirror"}
              </button>
              <button style={tourButtonStyle} onClick={toggleFloorTone}>
                {floorTone === "dark" ? "Light floor (F)" : "Dark floor (F)"}
              </button>
              <button style={tourButtonStyle} aria-pressed={showWallUsage}
                onClick={() => setShowWallUsage(prev => !prev)}>
                {showWallUsage ? "Hide wall materials (Shift+L)" : "Wall materials (Shift+L)"}
              </button>
              <span style={{ ...tourButtonStyle, cursor: "default" }}>Aim at a wall and press E</span>
            </>
          )}
          {tool === "measure" && (
            <button style={tourButtonStyle} aria-pressed={isMeasuring}
              onClick={() => setMeasuring(prev => !prev)}>
              {isMeasuring ? "Stop measuring (M)" : "Measure (M)"}
            </button>
          )}
          {tool && <button style={tourButtonStyle} onClick={() => selectTool(null)}>Hide tools</button>}
        </div>
        {realSun && <SunPanel clock={sunClock} />}
        {/* Keep the download mounted so reopening video never downloads it again. */}
        <div hidden={tool !== "video"}>
          <div style={tourPanelStyle}>
            <select aria-label="Fly-in" style={tourButtonStyle} value={tourRoom}
              onChange={(event) => setTourRoom(event.target.value)}>
              <option value="house">Whole house</option>
              {["First floor", "Second floor"].map((floor) => (
                <optgroup key={floor} label={floor}>
                  {roomTours.filter((r) => r.floor === floor).map((r) => (
                    <option key={r.id} value={r.id}>{r.label}</option>
                  ))}
                </optgroup>
              ))}
            </select>
            <button style={tourButtonStyle} onClick={() => startTour("preview")}>
              {room ? room.label : "Tour"} · {secondsOf(tourShots)}s (V)
            </button>
            <button style={tourButtonStyle} onClick={() => startTour("record")}>
              Record 1080p (R)
            </button>
            {video && <VideoDownload video={video.blob} name={video.name} />}
            {tourError && <span role="alert" style={tourButtonStyle}>{tourError}</span>}
          </div>
        </div>
        {tool === "wallpapers" && !menuWall && !showOverlay && (
          <AimCross active={!!aimedWall} />
        )}
        {tool === "wallpapers" && aimedWall && !menuWall && !showOverlay && (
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
      </div>
      {tourMode && (
        <button style={{ ...tourButtonStyle, ...wallHintStyle, pointerEvents: "auto" }}
          onClick={finishTour}>
          {tourMode === "record" ? "● Recording · Stop & save" : "End tour"} (Esc)
        </button>
      )}
      <SceneBoundary>
      <LoadingScreen ready={ready} />
      <Canvas
        id="house-view"
        frameloop={continuous ? "always" : "demand"}
        shadows
        dpr={recording ? 1 : [1, 2]}
        resize={{ offsetSize: true }}
        style={recording ? {
          ...recordingSize, position: "absolute", left: "50%", top: "50%",
          transform: `translate(-50%, -50%) scale(${previewScale})`,
        } : undefined}
        camera={{ fov: 65, position: [0, 5, 10] }}
        gl={{
          // The EffectComposer does its own MSAA, so canvas AA would only cost FPS
          antialias: false,
          powerPreference: "high-performance",
        }}
        onCreated={({ gl }) => setCanvasEl(gl.domElement)}
      >
        <Suspense fallback={null}>
        {/* Daylight preset in data/lightingPresets.ts; the "sun" tool replaces it with the real sun */}
        <SceneLighting lighting={lighting} wholePlot={realSun}
          shadowLayout={ready ? (isFurnitureHidden ? "empty" : entranceFinish) : null} />
        <OpenSpaceLights on={lightsOn} />
        <FloorVariant tone={floorTone} />
        <EntranceFloor />

        <Physics
          shouldInvalidate={false}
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
          <Player touring={!!tourMode} onReady={ready ? undefined : () => setReady(true)} />
          <Windows />
          <Doors touring={!!tourMode} onHint={setDoorHint}
            enabled={ready && !tourMode && !consoleOpen && !menuWall && !showOverlay && !isMeasuring} />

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
                if (!tourMode) setShowOverlay(true);
              }}
            />
          ))}

          {!isFurnitureHidden &&
            furnitureModels.map((model, index) => (
              <PhysicsObject
                key={`furn-${index}`}
                url={model.model}
                surfaces={model.surfaces}
                collisionBoxes={model.collisionBoxes}
                indoorReflections={model.name === "bathroomShower" && lighting.sky}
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

        {!isFurnitureHidden && <VanityMirror />}
        {!isFurnitureHidden && <EntranceWall finish={entranceFinish} />}
        {tourMode ? (
          <HouseTour mode={tourMode} shots={tourShots} onFinish={finishTour} onError={tourFailed} onVideo={saveVideo} />
        ) : <PointerLockControls selector="#house-view canvas" />}
        <WallPainter
          enabled={tool === "wallpapers" && !consoleOpen && !menuWall && !showOverlay}
          onAim={setAimedWall}
          onOpen={openWallMenu}
        />
        {isMeasuring && <MeasureTool onReading={setMeasureReading} />}

        <PostEffects lighting={lighting} />
        </Suspense>
      </Canvas>
      </SceneBoundary>
    </div>
  );
}

function VideoDownload({ video, name }: { video: Blob; name: string }) {
  const link = useRef<HTMLAnchorElement>(null);
  useEffect(() => {
    const href = URL.createObjectURL(video);
    const anchor = link.current!;
    anchor.href = href;
    const download = window.setTimeout(() => anchor.click(), 0);
    return () => {
      window.clearTimeout(download);
      URL.revokeObjectURL(href);
    };
  }, [video]);
  return (
    <a style={tourButtonStyle} ref={link}
      download={`${name}.${video.type.includes("mp4") ? "mp4" : "webm"}`}>
      Save last video
    </a>
  );
}

// Small cross at the screen centre, where the wall painter aims; amber when on a wall
function AimCross({ active }: { active: boolean }) {
  const color = active ? "#ffc94d" : "rgba(255,255,255,0.85)";
  const bar: React.CSSProperties = { position: "absolute", background: color, boxShadow: "0 0 2px rgba(0,0,0,0.8)" };
  return (
    <div aria-hidden style={{ position: "absolute", left: "50%", top: "50%", width: 18, height: 18,
      transform: "translate(-50%, -50%)", zIndex: 10, pointerEvents: "none" }}>
      <div style={{ ...bar, left: 8, top: 0, width: 2, height: 18 }} />
      <div style={{ ...bar, top: 8, left: 0, width: 18, height: 2 }} />
    </div>
  );
}

const tourPanelStyle: React.CSSProperties = {
  position: "absolute", left: "1rem", top: "1rem", zIndex: 10,
  display: "flex", flexWrap: "wrap", gap: "0.5rem", maxWidth: "45%",
};

const tourButtonStyle: React.CSSProperties = {
  padding: "0.5rem 1rem", borderRadius: "8px", background: "#40332b",
  color: "#fff", cursor: "pointer", border: 0,
};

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
