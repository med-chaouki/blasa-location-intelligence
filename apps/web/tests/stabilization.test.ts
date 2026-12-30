import test from 'node:test';
import assert from 'node:assert/strict';
import {
  editDraft,
  editorForNavigation,
  hasRadiusMismatch,
  newEditor,
  normalizePlace,
  parseCoordinates,
  saveEditor,
} from '../src/editor.ts';
import { cameraOptions, captureCamera } from '../src/camera.ts';
import { readTheme, writeTheme } from '../src/preferences.ts';

const point = { lat: 33.59, lng: -7.62 };

test('create a draft, open and update only the explicitly opened draft', () => {
  const created = saveEditor([], newEditor(point, 'First'), 'save', 'one');
  assert.equal(created[0].name, 'First');
  const editing = editDraft(created[0]);
  assert.equal(editing.editingId, 'one');
  const updated = saveEditor(
    created,
    { ...editing, name: 'Updated', radius: 300 },
    'save',
    'unused',
  );
  assert.equal(updated.length, 1);
  assert.equal(updated[0].name, 'Updated');
  assert.equal(created[0].name, 'First');
});

test('Save As creates an independent draft and preserves the original', () => {
  const drafts = saveEditor([], newEditor(point, 'Original'), 'save', 'one');
  const copies = saveEditor(
    drafts,
    { ...editDraft(drafts[0]), name: 'Copy' },
    'copy',
    'two',
  );
  assert.deepEqual(
    copies.map((d) => d.name),
    ['Copy', 'Original'],
  );
  assert.throws(() =>
    saveEditor(
      drafts,
      { ...editDraft(drafts[0]), editingId: 'missing' },
      'save',
      'three',
    ),
  );
});

test('navigation into Evaluate starts a new draft without modifying saved data', () => {
  const drafts = saveEditor([], newEditor(point, 'Original'), 'save', 'one');
  const editing = editDraft(drafts[0]);
  const away = editorForNavigation(editing, 'Evaluate', 'Explore');
  const fresh = editorForNavigation(away, 'Explore', 'Evaluate');
  assert.equal(fresh.editingId, null);
  assert.equal(fresh.latitude, '');
  assert.equal(drafts[0].name, 'Original');
  assert.equal(
    editorForNavigation(editing, 'Evaluate', 'Evaluate').editingId,
    'one',
  );
});

test('coordinates require finite values within geographic bounds', () => {
  for (const [lat, lng] of [
    ['', '0'],
    ['91', '0'],
    ['0', '181'],
    ['NaN', '0'],
    ['0', 'Infinity'],
  ]) {
    assert.equal(parseCoordinates(lat, lng), null);
  }
  assert.deepEqual(parseCoordinates('-90', '180'), { lat: -90, lng: 180 });
  assert.deepEqual(parseCoordinates('33.59', '-7.62'), point);
  assert.throws(() => saveEditor([], newEditor(), 'save', 'bad'));
});

test('comparison detects different radii without changing metadata', () => {
  const first = saveEditor([], newEditor(point, 'First'), 'save', 'one')[0];
  assert.equal(hasRadiusMismatch([first, { ...first, id: 'two' }]), false);
  assert.equal(
    hasRadiusMismatch([first, { ...first, id: 'two', radius: 300 }]),
    true,
  );
});

test('theme persists and camera is restored independently of theme', () => {
  const values = new Map<string, string>();
  const storage = {
    getItem: (key: string) => values.get(key) ?? null,
    setItem: (key: string, value: string) => {
      values.set(key, value);
    },
  };
  assert.equal(readTheme(storage), 'dark');
  writeTheme(storage, 'light');
  assert.equal(readTheme(storage), 'light');
  const camera = captureCamera({
    getCenter: () => point,
    getZoom: () => 15,
    getBearing: () => 30,
    getPitch: () => 20,
  });
  assert.deepEqual(cameraOptions(camera, { lat: 0, lng: 0 }), {
    center: [-7.62, 33.59],
    zoom: 15,
    bearing: 30,
    pitch: 20,
  });
  assert.deepEqual(cameraOptions(null, point).center, [-7.62, 33.59]);
});

test('neighborhood search ignores accents and case', () => {
  assert.equal(normalizePlace(' Maârif '), normalizePlace('MAARIF'));
});
