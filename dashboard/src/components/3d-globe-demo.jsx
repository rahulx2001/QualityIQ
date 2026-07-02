"use client";

import { Globe3D } from "./ui/3d-globe";

const defaultMarkers = [
  { lat: 37.78, lng: -122.44, src: "", label: "San Francisco", size: 0.06 },
  { lat: 51.51, lng: -0.13, src: "", label: "London", size: 0.06 },
  { lat: 35.68, lng: 139.65, src: "", label: "Tokyo", size: 0.06 },
  { lat: 48.86, lng: 2.35, src: "", label: "Paris", size: 0.06 },
  { lat: -33.87, lng: 151.21, src: "", label: "Sydney", size: 0.06 },
  { lat: 40.71, lng: -74.01, src: "", label: "New York", size: 0.06 },
];

export default function Globe3DDemo() {
  return (
    <div className="vision-globe-stage" aria-hidden="true">
      <Globe3D
        markers={defaultMarkers}
        config={{
          radius: 2,
          globeColor: "#080d2b",
          showAtmosphere: true,
          atmosphereColor: "#4d8aff",
          atmosphereIntensity: 1.4,
          atmosphereBlur: 3,
          bumpScale: 5,
          autoRotateSpeed: 0.4,
          enableZoom: false,
          enablePan: false,
          minDistance: 5,
          maxDistance: 15,
          markerSize: 0,
          showWireframe: true,
          wireframeColor: "#4a9eff",
          ambientIntensity: 0.7,
          pointLightIntensity: 1.5,
          backgroundColor: null,
        }}
      />
    </div>
  );
}
