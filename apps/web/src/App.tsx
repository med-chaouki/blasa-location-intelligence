import { lazy, Suspense, useEffect, useRef, useState } from 'react';
import {
  BookOpen,
  Bookmark,
  Check,
  ChevronRight,
  Columns2,
  Crosshair,
  Info,
  Layers3,
  Menu,
  Moon,
  Sun,
  X,
} from 'lucide-react';
import { places, type Draft, type Point, type Screen } from './types';
import {
  editDraft,
  editorForNavigation,
  newEditor,
  parseCoordinates,
  saveEditor,
  type Editor,
} from './editor';
import { readTheme, writeTheme } from './preferences';
import {
  EvaluatePanel,
  ExplorePanel,
  WorkspaceScreen,
} from './components/Screens';

import { PlaceSearch } from './components/PlaceSearch';

const MapView = lazy(() => import('./components/MapView'));
const navigation = [
  { label: 'Explore', icon: Layers3, slug: 'explore' },
  { label: 'Evaluate', icon: Crosshair, slug: 'evaluate' },
  { label: 'Compare', icon: Columns2, slug: 'compare' },
  { label: 'Saved', icon: Bookmark, slug: 'saved' },
  { label: 'Data & methodology', icon: BookOpen, slug: 'methodology' },
] as const;

function currentScreen(): Screen {
  return (
    navigation.find((item) => item.slug === window.location.hash.slice(1))
      ?.label ?? 'Explore'
  );
}

function readDrafts(strict = false): Draft[] {
  try {
    const value: unknown = JSON.parse(
      localStorage.getItem('blasa-drafts') ?? '[]',
    );
    if (!Array.isArray(value)) {
      if (strict) throw new Error('Invalid stored drafts');
      return [];
    }
    const valid = value.filter(
      (d): d is Draft =>
        d &&
        typeof d.id === 'string' &&
        typeof d.name === 'string' &&
        Number.isFinite(d.point?.lng) &&
        Number.isFinite(d.point?.lat) &&
        Math.abs(d.point.lat) <= 90 &&
        Math.abs(d.point.lng) <= 180 &&
        [300, 500, 1000].includes(d.radius) &&
        typeof d.pinned === 'boolean',
    );
    if (strict && valid.length !== value.length)
      throw new Error('Invalid stored drafts');
    return valid;
  } catch {
    if (strict) throw new Error('Unable to read stored drafts');
    return [];
  }
}

export function App() {
  const [screen, setScreen] = useState<Screen>(currentScreen);
  const [theme, setTheme] = useState(() => readTheme(localStorage));
  const [drafts, setDrafts] = useState<Draft[]>(readDrafts);
  const [selected, setSelected] = useState(places[1]);
  const [target, setTarget] = useState<Point & { revision: number }>({
    lng: places[1].lng,
    lat: places[1].lat,
    revision: 0,
  });
  const [editor, setEditor] = useState<Editor>(() => newEditor());
  const candidate = parseCoordinates(editor.latitude, editor.longitude);
  const screenRef = useRef(screen);
  const [menuOpen, setMenuOpen] = useState(false);
  const [compareIds, setCompareIds] = useState<string[]>([]);
  const [storageError, setStorageError] = useState(false);
  const searchInput = useRef<HTMLInputElement>(null);
  const menuButton = useRef<HTMLButtonElement>(null);
  const sidebar = useRef<HTMLElement>(null);
  const wasMenuOpen = useRef(false);

  useEffect(() => {
    if (menuOpen) {
      wasMenuOpen.current = true;
      sidebar.current
        ?.querySelector<HTMLButtonElement>('.mobile-close')
        ?.focus();
    } else if (wasMenuOpen.current) {
      wasMenuOpen.current = false;
      menuButton.current?.focus();
    }
  }, [menuOpen]);

  useEffect(() => {
    const media = window.matchMedia('(min-width: 851px)');
    const close = () => {
      if (media.matches) setMenuOpen(false);
    };
    media.addEventListener('change', close);
    return () => media.removeEventListener('change', close);
  }, []);

  useEffect(() => {
    const onHash = () => {
      const next = currentScreen();
      const previous = screenRef.current;
      setEditor((old) => editorForNavigation(old, previous, next));
      screenRef.current = next;
      setScreen(next);
      setMenuOpen(false);
    };
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setMenuOpen(false);
      }
    };
    window.addEventListener('hashchange', onHash);
    window.addEventListener('keydown', onKey);
    return () => {
      window.removeEventListener('hashchange', onHash);
      window.removeEventListener('keydown', onKey);
    };
  }, []);
  useEffect(() => {
    writeTheme(localStorage, theme);
  }, [theme]);
  useEffect(() => {
    const sync = (event: StorageEvent) => {
      if (event.key === 'blasa-drafts' || event.key === null)
        setDrafts(readDrafts());
    };
    window.addEventListener('storage', sync);
    return () => window.removeEventListener('storage', sync);
  }, []);
  function commitDrafts(update: (current: Draft[]) => Draft[]): boolean {
    try {
      const next = update(readDrafts(true));
      localStorage.setItem('blasa-drafts', JSON.stringify(next));
      setDrafts(next);
      setStorageError(false);
      return true;
    } catch {
      setStorageError(true);
      return false;
    }
  }

  function navigate(next: Screen) {
    const previous = screenRef.current;
    setEditor((old) => editorForNavigation(old, previous, next));
    if (next === 'Explore')
      setTarget((old) => ({ ...selected, revision: old.revision + 1 }));
    screenRef.current = next;
    const item = navigation.find((entry) => entry.label === next);
    if (item) window.location.hash = item.slug;
    setScreen(next);
    setMenuOpen(false);
  }
  function goToPlace(place: (typeof places)[number]) {
    navigate('Explore');
    setSelected(place);
    setTarget((old) => ({ ...place, revision: old.revision + 1 }));
  }
  function evaluate(point?: Point) {
    navigate('Evaluate');
    setEditor(newEditor(point, point ? selected.name : ''));
    if (point) setTarget((old) => ({ ...point, revision: old.revision + 1 }));
  }
  function saveDraft(mode: 'save' | 'copy') {
    if (!candidate) return;
    if (
      mode === 'save' &&
      editor.editingId &&
      !window.confirm('Replace the saved draft with these changes?')
    )
      return;
    if (
      !commitDrafts((current) =>
        saveEditor(current, editor, mode, crypto.randomUUID()),
      )
    )
      return;
    setEditor(newEditor());
    navigate('Saved');
  }
  function openDraft(draft: Draft) {
    navigate('Evaluate');
    setEditor(editDraft(draft));
    setTarget((old) => ({ ...draft.point, revision: old.revision + 1 }));
  }
  const active = navigation.find((item) => item.label === screen)!;
  return (
    <div className={`app-shell theme-${theme}`}>
      {menuOpen && (
        <button
          className="sidebar-backdrop"
          aria-label="Close navigation"
          onClick={() => setMenuOpen(false)}
        />
      )}
      <aside
        ref={sidebar}
        className={`sidebar ${menuOpen ? 'sidebar-open' : ''}`}
        role={menuOpen ? 'dialog' : undefined}
        aria-modal={menuOpen || undefined}
        aria-label={menuOpen ? 'Workspace navigation' : undefined}
        onKeyDown={(event) => {
          if (!menuOpen || event.key !== 'Tab') return;
          const items =
            sidebar.current?.querySelectorAll<HTMLButtonElement>('button');
          if (!items?.length) return;
          const first = items[0],
            last = items[items.length - 1];
          if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
          } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
          }
        }}
      >
        <div className="brand-row">
          <img
            src={`/brand/blasa-logo-${theme}.svg`}
            alt="BLASA"
            className="brand-logo"
          />
          <span className="city-badge">CAS</span>
          <button
            className="mobile-close icon-button"
            aria-label="Close navigation"
            onClick={() => setMenuOpen(false)}
          >
            <X size={18} />
          </button>
        </div>
        <div className="nav-label">Workspace</div>
        <nav className="navigation" aria-label="Workspace navigation">
          {navigation.map(({ label, icon: Icon }) => (
            <button
              key={label}
              className={`nav-item ${screen === label ? 'active' : ''}`}
              aria-current={screen === label ? 'page' : undefined}
              onClick={() => navigate(label)}
            >
              <Icon size={17} strokeWidth={1.7} />
              <span>{label}</span>
              {label === 'Saved' && drafts.length > 0 && (
                <small>{drafts.length}</small>
              )}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="scope-note">
            <Info size={15} />
            <div>
              <strong>V1 · Cafés only</strong>
              <p>Other business categories are planned for later.</p>
            </div>
          </div>
          <div className="workspace-card">
            <span className="avatar">BL</span>
            <div>
              <strong>BLASA workspace</strong>
              <small>Casablanca, Morocco</small>
            </div>
          </div>
        </div>
      </aside>
      <div className="workspace">
        <header className="topbar">
          <button
            ref={menuButton}
            className="menu-toggle icon-button"
            aria-label="Open navigation"
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen(true)}
          >
            <Menu size={20} />
          </button>
          <div className="breadcrumbs">
            <span>Casablanca</span>
            <ChevronRight size={14} />
            <strong>{active.label}</strong>
          </div>
          <div className="header-actions">
            <PlaceSearch inputRef={searchInput} onSelect={goToPlace} />
            <button
              className="icon-button"
              aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
              title="Switch theme"
              onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
            >
              {theme === 'dark' ? <Sun size={19} /> : <Moon size={19} />}
            </button>
            <button
              className="icon-button info-button"
              aria-label="Open methodology"
              title="Methodology"
              onClick={() => navigate('Data & methodology')}
            >
              <Info size={19} />
            </button>
            <span className="avatar header-avatar" title="BLASA workspace">
              BL
            </span>
          </div>
        </header>
        <main
          className={`main-content ${screen === 'Explore' || screen === 'Evaluate' ? 'map-screen' : ''}`}
        >
          {storageError && (
            <div className="notice storage-error" role="alert">
              Could not update browser storage. Your saved drafts were left
              unchanged. Check storage and whether the draft still exists.
            </div>
          )}
          {(screen === 'Explore' || screen === 'Evaluate') && (
            <>
              {screen === 'Evaluate' && (
                <EvaluatePanel
                  editor={editor}
                  onChange={setEditor}
                  onCenter={() => {
                    if (candidate)
                      setTarget((old) => ({
                        ...candidate,
                        revision: old.revision + 1,
                      }));
                  }}
                  onSave={saveDraft}
                />
              )}
              <Suspense
                fallback={<div className="map-loading">Loading map…</div>}
              >
                <MapView
                  theme={theme}
                  target={target}
                  point={screen === 'Evaluate' ? candidate : selected}
                  showRadius={screen === 'Evaluate'}
                  radius={editor.radius}
                  onPick={
                    screen === 'Evaluate'
                      ? (point) =>
                          setEditor((old) => ({
                            ...old,
                            latitude: String(point.lat),
                            longitude: String(
                              ((((point.lng + 180) % 360) + 360) % 360) - 180,
                            ),
                          }))
                      : undefined
                  }
                />
              </Suspense>
              {screen === 'Explore' && (
                <ExplorePanel
                  place={selected.name}
                  onCenter={() =>
                    setTarget((old) => ({
                      ...selected,
                      revision: old.revision + 1,
                    }))
                  }
                  onEvaluate={() => evaluate(selected)}
                  onMethod={() => navigate('Data & methodology')}
                />
              )}
            </>
          )}
          {screen !== 'Explore' && screen !== 'Evaluate' && (
            <WorkspaceScreen
              screen={screen}
              drafts={drafts}
              compareIds={compareIds}
              onCompareIds={setCompareIds}
              onNavigate={navigate}
              onOpen={openDraft}
              onPin={(id) =>
                commitDrafts((current) =>
                  current.map((d) =>
                    d.id === id ? { ...d, pinned: !d.pinned } : d,
                  ),
                )
              }
              onRemove={(id) => {
                if (
                  commitDrafts((current) => current.filter((d) => d.id !== id))
                )
                  setCompareIds((old) => old.filter((x) => x !== id));
              }}
              onNew={() => evaluate()}
            />
          )}
        </main>
      </div>
      <nav className="bottom-nav" aria-label="Mobile navigation">
        {navigation.map(({ label, icon: Icon }) => (
          <button
            key={label}
            className={screen === label ? 'active' : ''}
            onClick={() => navigate(label)}
          >
            <Icon size={19} />
            <span>{label === 'Data & methodology' ? 'Method' : label}</span>
          </button>
        ))}
      </nav>
      <span className="sr-only">
        <Check size={12} /> BLASA workspace
      </span>
    </div>
  );
}
