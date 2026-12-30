import type { Draft, Point, Screen } from './types.ts';

export type Editor = {
  editingId: string | null;
  name: string;
  latitude: string;
  longitude: string;
  radius: number;
};

export function parseCoordinates(
  latitude: string,
  longitude: string,
): Point | null {
  if (!latitude.trim() || !longitude.trim()) return null;
  const lat = Number(latitude);
  const lng = Number(longitude);
  if (
    !Number.isFinite(lat) ||
    !Number.isFinite(lng) ||
    Math.abs(lat) > 90 ||
    Math.abs(lng) > 180
  )
    return null;
  return { lat, lng };
}

export function newEditor(point?: Point, name = ''): Editor {
  return {
    editingId: null,
    name,
    latitude: point ? String(point.lat) : '',
    longitude: point ? String(point.lng) : '',
    radius: 500,
  };
}

export function editDraft(draft: Draft): Editor {
  return {
    ...newEditor(draft.point, draft.name),
    editingId: draft.id,
    radius: draft.radius,
  };
}

export function editorForNavigation(
  editor: Editor,
  from: Screen,
  to: Screen,
): Editor {
  return to === 'Evaluate' && from !== to ? newEditor() : editor;
}

export function saveEditor(
  drafts: Draft[],
  editor: Editor,
  mode: 'save' | 'copy',
  id: string,
): Draft[] {
  const point = parseCoordinates(editor.latitude, editor.longitude);
  if (!point || ![300, 500, 1000].includes(editor.radius))
    throw new Error('Invalid candidate');
  const name =
    editor.name.trim() ||
    `Candidate ${point.lat.toFixed(4)}, ${point.lng.toFixed(4)}`;
  if (mode === 'save' && editor.editingId) {
    if (!drafts.some((draft) => draft.id === editor.editingId))
      throw new Error('Draft no longer exists');
    return drafts.map((draft) =>
      draft.id === editor.editingId
        ? { ...draft, name, point, radius: editor.radius }
        : draft,
    );
  }
  if (drafts.some((draft) => draft.id === id))
    throw new Error('Duplicate draft ID');
  return [{ id, name, point, radius: editor.radius, pinned: false }, ...drafts];
}

export function normalizePlace(value: string): string {
  return value
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .trim();
}

export function hasRadiusMismatch(drafts: Draft[]): boolean {
  return new Set(drafts.map((draft) => draft.radius)).size > 1;
}

export type Camera = {
  center: [number, number];
  zoom: number;
  bearing: number;
  pitch: number;
};
