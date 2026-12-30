export type Theme = 'dark' | 'light';
export type PreferenceStorage = Pick<Storage, 'getItem' | 'setItem'>;

export function readTheme(storage: PreferenceStorage): Theme {
  try {
    return storage.getItem('blasa-theme') === 'light' ? 'light' : 'dark';
  } catch {
    return 'dark';
  }
}

export function writeTheme(storage: PreferenceStorage, theme: Theme): void {
  try {
    storage.setItem('blasa-theme', theme);
  } catch {
    /* Theme remains usable in memory. */
  }
}
