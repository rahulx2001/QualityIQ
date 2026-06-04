"use client";

import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { Html, OrbitControls } from "@react-three/drei";
import * as THREE from "three";

const CONTINENTS = [
    [[70, -165], [70, -90], [58, -60], [32, -78], [16, -96], [30, -118], [48, -128], [60, -145]],
    [[12, -72], [6, -50], [-8, -36], [-22, -42], [-38, -58], [-55, -70], [-42, -76], [-12, -74]],
    [[35, 10], [30, 32], [10, 42], [-16, 38], [-35, 20], [-22, 8], [8, 8], [18, -15], [31, -8]],
    [[70, -10], [60, 35], [45, 35], [36, -8], [48, -10], [58, 8]],
    [[75, 42], [72, 150], [55, 164], [35, 136], [20, 112], [6, 100], [24, 62], [42, 42]],
    [[23, 70], [22, 90], [8, 78], [15, 73]],
    [[-10, 115], [-14, 146], [-35, 150], [-36, 116], [-22, 112]],
    [[-12, 48], [-25, 48], [-24, 43], [-14, 45]],
];

const defaultConfig = {
    radius: 2,
    globeColor: "#102257",
    showAtmosphere: true,
    atmosphereColor: "#4da6ff",
    atmosphereIntensity: 1.2,
    atmosphereBlur: 3,
    bumpScale: 5,
    autoRotateSpeed: 0.3,
    enableZoom: false,
    enablePan: false,
    minDistance: 5,
    maxDistance: 15,
    markerSize: 0.06,
    showWireframe: true,
    wireframeColor: "#4a9eff",
    ambientIntensity: 0.85,
    pointLightIntensity: 1.7,
    backgroundColor: null,
};

function latLngToVector3(lat, lng, radius) {
    const phi = (90 - lat) * (Math.PI / 180);
    const theta = (lng + 180) * (Math.PI / 180);
    const x = -(radius * Math.sin(phi) * Math.cos(theta));
    const z = radius * Math.sin(phi) * Math.sin(theta);
    const y = radius * Math.cos(phi);
    return new THREE.Vector3(x, y, z);
}

function makeEarthTexture() {
    const canvas = document.createElement("canvas");
    canvas.width = 2048;
    canvas.height = 1024;
    const ctx = canvas.getContext("2d");

    // Deep navy ocean background matching Vision UI PRO
    ctx.fillStyle = "#060b28";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Very subtle grid lines on the ocean
    ctx.strokeStyle = "rgba(60, 100, 180, 0.08)";
    ctx.lineWidth = 0.5;
    for (let x = 0; x <= canvas.width; x += 64) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, canvas.height);
        ctx.stroke();
    }
    for (let y = 64; y < canvas.height; y += 64) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(canvas.width, y);
        ctx.stroke();
    }

    // Create an offscreen continent mask to know where land is
    const maskCanvas = document.createElement("canvas");
    maskCanvas.width = canvas.width;
    maskCanvas.height = canvas.height;
    const maskCtx = maskCanvas.getContext("2d");
    maskCtx.fillStyle = "#000";
    maskCtx.fillRect(0, 0, maskCanvas.width, maskCanvas.height);
    maskCtx.fillStyle = "#fff";
    CONTINENTS.forEach((polygon) => {
        maskCtx.beginPath();
        polygon.forEach(([lat, lng], index) => {
            const x = ((lng + 180) / 360) * maskCanvas.width;
            const y = ((90 - lat) / 180) * maskCanvas.height;
            if (index === 0) maskCtx.moveTo(x, y);
            else maskCtx.lineTo(x, y);
        });
        maskCtx.closePath();
        maskCtx.fill();
    });
    const maskData = maskCtx.getImageData(0, 0, maskCanvas.width, maskCanvas.height).data;

    // Render dotted point-cloud continents (the Vision UI PRO signature look)
    const dotSpacing = 6; // spacing between dots in pixels
    const dotRadius = 1.6;
    for (let py = 0; py < canvas.height; py += dotSpacing) {
        for (let px = 0; px < canvas.width; px += dotSpacing) {
            const maskIndex = (py * canvas.width + px) * 4;
            if (maskData[maskIndex] > 128) {
                // This pixel is land — draw a glowing dot
                const brightness = 0.7 + Math.random() * 0.3;
                const r = Math.round(120 + 100 * brightness);
                const g = Math.round(160 + 80 * brightness);
                const b = Math.round(255 * brightness);
                ctx.beginPath();
                ctx.arc(px, py, dotRadius, 0, Math.PI * 2);
                ctx.fillStyle = `rgba(${r}, ${g}, ${b}, ${0.7 + brightness * 0.3})`;
                ctx.fill();
            }
        }
    }

    const texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;
    texture.anisotropy = 16;
    return texture;
}

function makeBumpTexture() {
    const canvas = document.createElement("canvas");
    canvas.width = 1024;
    canvas.height = 512;
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "#111";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = "#888";

    CONTINENTS.forEach((polygon) => {
        ctx.beginPath();
        polygon.forEach(([lat, lng], index) => {
            const x = ((lng + 180) / 360) * canvas.width;
            const y = ((90 - lat) / 180) * canvas.height;
            if (index === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
        });
        ctx.closePath();
        ctx.fill();
    });

    return new THREE.CanvasTexture(canvas);
}

function Marker({ marker, radius, defaultSize, onClick, onHover }) {
    const [hovered, setHovered] = useState(false);
    const groupRef = useRef(null);
    const imageGroupRef = useRef(null);
    const { camera } = useThree();

    const surfacePosition = useMemo(
        () => latLngToVector3(marker.lat, marker.lng, radius * 1.01),
        [marker.lat, marker.lng, radius],
    );
    const topPosition = useMemo(
        () => latLngToVector3(marker.lat, marker.lng, radius * 1.2),
        [marker.lat, marker.lng, radius],
    );
    const lineHeight = topPosition.distanceTo(surfacePosition);

    useFrame(() => {
        if (!groupRef.current || !imageGroupRef.current) return;
        const worldPos = new THREE.Vector3();
        imageGroupRef.current.getWorldPosition(worldPos);
        const markerDirection = worldPos.clone().normalize();
        const cameraDirection = camera.position.clone().normalize();
        groupRef.current.visible = markerDirection.dot(cameraDirection) > 0.08;
    });

    const handlePointerEnter = useCallback(() => {
        setHovered(true);
        onHover?.(marker);
    }, [marker, onHover]);

    const handlePointerLeave = useCallback(() => {
        setHovered(false);
        onHover?.(null);
    }, [onHover]);

    const { lineCenter, lineQuaternion } = useMemo(() => {
        const center = surfacePosition.clone().lerp(topPosition, 0.5);
        const direction = topPosition.clone().sub(surfacePosition).normalize();
        const quaternion = new THREE.Quaternion();
        quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), direction);
        return { lineCenter: center, lineQuaternion: quaternion };
    }, [surfacePosition, topPosition]);

    const markerSize = marker.size || defaultSize;

    return (
        <group ref={groupRef}>
            <mesh position={lineCenter} quaternion={lineQuaternion}>
                <cylinderGeometry args={[0.004, 0.004, lineHeight, 8]} />
                <meshBasicMaterial color={hovered ? "#ffffff" : "#94a3b8"} transparent opacity={hovered ? 0.9 : 0.62} />
            </mesh>
            <mesh position={surfacePosition} quaternion={lineQuaternion}>
                <coneGeometry args={[0.024, 0.06, 10]} />
                <meshBasicMaterial color={hovered ? "#ffffff" : "#3b82f6"} />
            </mesh>
            <group ref={imageGroupRef} position={topPosition}>
                <Html transform center sprite distanceFactor={10}>
                    <button
                        type="button"
                        aria-label={marker.label || "Globe marker"}
                        className="globe-marker"
                        style={{
                            width: `${Math.max(8, markerSize * 150)}px`,
                            height: `${Math.max(8, markerSize * 150)}px`,
                            transform: hovered ? "scale(1.25)" : "scale(1)",
                        }}
                        onMouseEnter={handlePointerEnter}
                        onMouseLeave={handlePointerLeave}
                        onClick={() => onClick?.(marker)}
                    >
                        <img src={marker.src} alt={marker.label || "Marker"} draggable={false} />
                    </button>
                </Html>
            </group>
        </group>
    );
}

function RotatingGlobe({ config, markers, onMarkerClick, onMarkerHover }) {
    const earthTexture = useMemo(() => makeEarthTexture(), []);
    const bumpTexture = useMemo(() => makeBumpTexture(), []);
    const geometry = useMemo(() => new THREE.SphereGeometry(config.radius, 96, 96), [config.radius]);
    const wireframeGeometry = useMemo(() => new THREE.SphereGeometry(config.radius * 1.004, 42, 24), [config.radius]);

    return (
        <group>
            <mesh geometry={geometry}>
                <meshStandardMaterial
                    color={config.globeColor}
                    map={earthTexture}
                    bumpMap={bumpTexture}
                    bumpScale={config.bumpScale * 0.012}
                    roughness={0.55}
                    metalness={0.15}
                    emissive="#0a1a4a"
                    emissiveIntensity={0.3}
                />
            </mesh>
            {config.showWireframe && (
                <mesh geometry={wireframeGeometry}>
                    <meshBasicMaterial color={config.wireframeColor} wireframe transparent opacity={0.11} />
                </mesh>
            )}
            {markers.filter(m => (m.size || config.markerSize) > 0 && m.src).map((marker, index) => (
                <Marker
                    key={`${marker.lat}-${marker.lng}-${index}`}
                    marker={marker}
                    radius={config.radius}
                    defaultSize={config.markerSize}
                    onClick={onMarkerClick}
                    onHover={onMarkerHover}
                />
            ))}
        </group>
    );
}

function Atmosphere({ radius, color, intensity, blur }) {
    const fresnelPower = Math.max(0.5, 5 - blur);
    const atmosphereMaterial = useMemo(
        () =>
            new THREE.ShaderMaterial({
                uniforms: {
                    atmosphereColor: { value: new THREE.Color(color) },
                    intensity: { value: intensity },
                    fresnelPower: { value: fresnelPower },
                },
                vertexShader: `
                    varying vec3 vNormal;
                    varying vec3 vPosition;
                    void main() {
                        vNormal = normalize(normalMatrix * normal);
                        vPosition = (modelViewMatrix * vec4(position, 1.0)).xyz;
                        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
                    }
                `,
                fragmentShader: `
                    uniform vec3 atmosphereColor;
                    uniform float intensity;
                    uniform float fresnelPower;
                    varying vec3 vNormal;
                    varying vec3 vPosition;
                    void main() {
                        float fresnel = pow(1.0 - abs(dot(vNormal, normalize(-vPosition))), fresnelPower);
                        gl_FragColor = vec4(atmosphereColor, fresnel * intensity);
                    }
                `,
                side: THREE.BackSide,
                transparent: true,
                depthWrite: false,
            }),
        [color, intensity, fresnelPower],
    );

    return (
        <mesh scale={[1.16, 1.16, 1.16]}>
            <sphereGeometry args={[radius, 64, 32]} />
            <primitive object={atmosphereMaterial} attach="material" />
        </mesh>
    );
}

function Scene({ markers, config, onMarkerClick, onMarkerHover }) {
    const { camera } = useThree();

    useEffect(() => {
        camera.position.set(0, 0, config.radius * 3.6);
        camera.lookAt(0, 0, 0);
    }, [camera, config.radius]);

    return (
        <>
            <ambientLight intensity={config.ambientIntensity} />
            <directionalLight position={[config.radius * 5, config.radius * 2, config.radius * 5]} intensity={config.pointLightIntensity} />
            <directionalLight position={[-config.radius * 3, config.radius, -config.radius * 2]} intensity={config.pointLightIntensity * 0.35} color="#88ccff" />
            <RotatingGlobe config={config} markers={markers} onMarkerClick={onMarkerClick} onMarkerHover={onMarkerHover} />
            {config.showAtmosphere && (
                <Atmosphere
                    radius={config.radius}
                    color={config.atmosphereColor}
                    intensity={config.atmosphereIntensity}
                    blur={config.atmosphereBlur}
                />
            )}
            <OrbitControls
                makeDefault
                enablePan={config.enablePan}
                enableZoom={config.enableZoom}
                minDistance={config.minDistance}
                maxDistance={config.maxDistance}
                rotateSpeed={0.4}
                autoRotate={config.autoRotateSpeed > 0}
                autoRotateSpeed={config.autoRotateSpeed}
                enableDamping
                dampingFactor={0.1}
            />
        </>
    );
}

function LoadingFallback() {
    return (
        <Html center>
            <span className="globe-loading">Loading globe...</span>
        </Html>
    );
}

export function Globe3D({ markers = [], config = {}, className = "", onMarkerClick, onMarkerHover }) {
    const mergedConfig = useMemo(() => ({ ...defaultConfig, ...config }), [config]);

    return (
        <div className={`globe3d-shell ${className}`}>
            <Canvas
                gl={{ antialias: true, alpha: true, powerPreference: "high-performance" }}
                dpr={[1, 2]}
                camera={{ fov: 45, near: 0.1, far: 1000, position: [0, 0, mergedConfig.radius * 3.6] }}
                style={{ background: mergedConfig.backgroundColor || "transparent" }}
            >
                <Suspense fallback={<LoadingFallback />}>
                    <Scene markers={markers} config={mergedConfig} onMarkerClick={onMarkerClick} onMarkerHover={onMarkerHover} />
                </Suspense>
            </Canvas>
        </div>
    );
}

export default Globe3D;
