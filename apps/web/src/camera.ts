import type { Camera } from './editor.ts';
import type { Point } from './types.ts';

type CameraSource = {
  getCenter(): { lng: number; lat: number };
  getZoom(): number;
  getBearing(): number;
  getPitch(): number;
};

export function captureCamera(map: CameraSource): Camera {
  const center = map.getCenter();
  return {
    center: [center.lng, center.lat],
    zoom: map.getZoom(),
    bearing: map.getBearing(),
    pitch: map.getPitch(),
  };
}

export function cameraOptions(saved: Camera | null, target: Point): Camera {
  return (
    saved ?? {
      center: [target.lng, target.lat],
      zoom: 13,
      bearing: 0,
      pitch: 0,
    }
  );
}
