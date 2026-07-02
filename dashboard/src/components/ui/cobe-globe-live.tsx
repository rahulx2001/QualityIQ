"use client"

import React, { useEffect, useRef, useCallback, useState } from "react"
import createGlobe from "cobe"

interface LiveMarker {
  id: string
  location: [number, number]
}

interface GlobeLiveProps {
  markers?: LiveMarker[]
  className?: string
  speed?: number
}

const defaultMarkers: LiveMarker[] = [
  { id: "sf", location: [37.78, -122.44] },
  { id: "london", location: [51.51, -0.13] },
  { id: "tokyo", location: [35.68, 139.65] },
  { id: "paris", location: [48.86, 2.35] },
  { id: "sydney", location: [-33.87, 151.21] },
  { id: "nyc", location: [40.71, -74.01] },
]

export function GlobeLive({
  markers = defaultMarkers,
  className = "",
  speed = 0.003,
}: GlobeLiveProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const pointerInteracting = useRef<{ x: number; y: number } | null>(null)
  const dragOffset = useRef({ phi: 0, theta: 0 })
  const phiOffsetRef = useRef(0)
  const thetaOffsetRef = useRef(0)
  const isPausedRef = useRef(false)
  const [liveViewers, setLiveViewers] = useState(2847)

  useEffect(() => {
    const interval = setInterval(() => {
      setLiveViewers((v) => Math.max(100, v + Math.floor(Math.random() * 21) - 8))
    }, 400)
    return () => clearInterval(interval)
  }, [])

  const handlePointerDown = useCallback((e: React.PointerEvent) => {
    pointerInteracting.current = { x: e.clientX, y: e.clientY }
    if (canvasRef.current) canvasRef.current.style.cursor = "grabbing"
    isPausedRef.current = true
  }, [])

  const handlePointerUp = useCallback(() => {
    if (pointerInteracting.current !== null) {
      phiOffsetRef.current += dragOffset.current.phi
      thetaOffsetRef.current += dragOffset.current.theta
      dragOffset.current = { phi: 0, theta: 0 }
    }
    pointerInteracting.current = null
    if (canvasRef.current) canvasRef.current.style.cursor = "grab"
    isPausedRef.current = false
  }, [])

  useEffect(() => {
    const handlePointerMove = (e: PointerEvent) => {
      if (pointerInteracting.current !== null) {
        dragOffset.current = {
          phi: (e.clientX - pointerInteracting.current.x) / 300,
          theta: (e.clientY - pointerInteracting.current.y) / 1000,
        }
      }
    }
    window.addEventListener("pointermove", handlePointerMove, { passive: true })
    window.addEventListener("pointerup", handlePointerUp, { passive: true })
    return () => {
      window.removeEventListener("pointermove", handlePointerMove)
      window.removeEventListener("pointerup", handlePointerUp)
    }
  }, [handlePointerUp])

  useEffect(() => {
    if (!canvasRef.current) return
    const canvas = canvasRef.current
    const container = canvas.parentElement
    if (!container) return

    let globe: ReturnType<typeof createGlobe> | null = null
    let phi = 0
    let currentWidth = 0

    function updateGlobe(rectWidth: number) {
      if (rectWidth === 0 || rectWidth === currentWidth) return

      if (globe) {
        globe.destroy()
        globe = null
      }

      currentWidth = rectWidth
      const dpr = Math.min(window.devicePixelRatio || 1, 2)

      // Setup COBE with elegant, dark, high-fidelity colors to match the Vision UI PRO dark style
      globe = createGlobe(canvas, {
        devicePixelRatio: dpr,
        width: rectWidth,
        height: rectWidth,
        phi: 0,
        theta: 0.2,
        dark: 1, // Render dark theme globe
        diffuse: 1.3,
        mapSamples: 16000,
        mapBrightness: 12,
        baseColor: [1, 1, 1], // Pure white continents for maximum visibility and crisp details
        markerColor: [0.95, 0.15, 0.15], // Radiant red indicator dots
        glowColor: [0.15, 0.35, 0.8], // Vibrant electric blue atmospheric glow matching the dashboard's design
        markerElevation: 0.015,
        markers: markers.map((m) => ({ location: m.location, size: 0.02, id: m.id })),
        arcs: [],
        arcColor: [0.9, 0.3, 0.3],
        arcWidth: 0.5,
        arcHeight: 0.25,
        opacity: 0.9,
        onRender: (state) => {
          if (!isPausedRef.current) phi += speed
          state.phi = phi + phiOffsetRef.current + dragOffset.current.phi
          state.theta = 0.2 + thetaOffsetRef.current + dragOffset.current.theta

          // Project markers in real-time onto 2D viewport coordinates
          const thetaVal = state.theta
          const phiVal = state.phi

          markers.forEach((m) => {
            const latRad = m.location[0] * Math.PI / 180
            const lonRad = m.location[1] * Math.PI / 180

            const x0 = Math.cos(latRad) * Math.sin(lonRad)
            const y0 = Math.sin(latRad)
            const z0 = Math.cos(latRad) * Math.cos(lonRad)

            // Rotate Y (phi)
            const x1 = x0 * Math.cos(phiVal) - z0 * Math.sin(phiVal)
            const y1 = y0
            const z1 = x0 * Math.sin(phiVal) + z0 * Math.cos(phiVal)

            // Rotate X (theta)
            const x2 = x1
            const y2 = y1 * Math.cos(thetaVal) - z1 * Math.sin(thetaVal)
            const z2 = y1 * Math.sin(thetaVal) + z1 * Math.cos(thetaVal)

            const visible = z2 > 0 ? 1 : 0
            const px = (rectWidth / 2) + x2 * (rectWidth / 2) * 0.96
            const py = (rectWidth / 2) - y2 * (rectWidth / 2) * 0.96

            // Update custom variables for standard percentage-based projection
            container.style.setProperty(`--cobe-visible-${m.id}`, visible ? '1' : '0')
            container.style.setProperty(`--cobe-x-${m.id}`, `${(px / rectWidth) * 100}%`)
            container.style.setProperty(`--cobe-y-${m.id}`, `${(py / rectWidth) * 100}%`)
          })
        }
      })

      canvas.style.opacity = "1"
    }

    const ro = new ResizeObserver((entries) => {
      for (let entry of entries) {
        const width = Math.round(entry.contentRect.width)
        if (width > 0) {
          updateGlobe(width)
        }
      }
    })
    ro.observe(container)

    // Initial check
    const initialWidth = container.offsetWidth
    if (initialWidth > 0) {
      updateGlobe(initialWidth)
    }

    return () => {
      ro.disconnect()
      if (globe) {
        globe.destroy()
      }
    }
  }, [markers, speed])

  return (
    <div className={`relative aspect-square select-none ${className}`} style={{ width: '100%', height: '100%', position: 'relative' }}>
      <style>{`
        @keyframes live-pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.6; }
        }
      `}</style>
      <canvas
        ref={canvasRef}
        onPointerDown={handlePointerDown}
        style={{
          width: "100%",
          height: "100%",
          display: "block",
          cursor: "grab",
          opacity: 1,
          borderRadius: "50%",
          touchAction: "none",
          pointerEvents: "auto", // Allow cursor drag interaction
        }}
      />
      {markers.map((m, i) => (
        <div
          key={m.id}
          style={{
            position: "absolute",
            left: `var(--cobe-x-${m.id}, 50%)`,
            top: `var(--cobe-y-${m.id}, 50%)`,
            transform: "translate(-50%, -100%)",
            marginTop: -16,
            display: "flex",
            alignItems: "center",
            gap: "0.4rem",
            padding: "0.35rem 0.6rem",
            background: "linear-gradient(135deg, #101435 0%, #060b28 100%)",
            border: "1px solid rgba(226,232,240,0.1)",
            borderRadius: 6,
            boxShadow: "0 4px 12px rgba(0,0,0,0.4)",
            pointerEvents: "none",
            whiteSpace: "nowrap",
            opacity: `var(--cobe-visible-${m.id}, 0)`,
            filter: `blur(calc((1 - var(--cobe-visible-${m.id}, 0)) * 8px))`,
            transition: "opacity 0.4s, filter 0.4s",
            zIndex: 10,
          }}
        >
          <span style={{
            width: 8,
            height: 8,
            background: "#ff3b30",
            borderRadius: "50%",
            boxShadow: "0 0 8px #ff3b30",
            animation: "live-pulse 1.5s ease-in-out infinite",
          }} />
          <span style={{
            fontFamily: "monospace",
            fontSize: "0.6rem",
            fontWeight: 600,
            letterSpacing: "0.1em",
            color: "#ff3b30",
            textTransform: "uppercase",
          }}>LIVE</span>
          <span style={{
            fontFamily: "system-ui, sans-serif",
            fontSize: "0.6rem",
            color: "rgba(255,255,255,0.7)",
            paddingLeft: "0.4rem",
            borderLeft: "1px solid rgba(255,255,255,0.2)",
          }}>
            {Math.floor(liveViewers * (0.3 + 0.7 * Math.pow(0.6, i))).toLocaleString()} watching
          </span>
        </div>
      ))}
    </div>
  )
}

export default GlobeLive
