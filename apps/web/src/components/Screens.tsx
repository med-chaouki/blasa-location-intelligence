import { useRef, useState, type ReactNode } from 'react';
import {
  ArrowRight,
  Bookmark,
  Check,
  Coffee,
  Columns2,
  Crosshair,
  Info,
  MapPin,
  Plus,
  Trash2,
  TriangleAlert,
} from 'lucide-react';
import type { Draft, Screen } from '../types';
import { hasRadiusMismatch, parseCoordinates, type Editor } from '../editor';

export function Notice({ children }: { children: ReactNode }) {
  return (
    <div className="notice">
      <TriangleAlert size={16} />
      <div>{children}</div>
    </div>
  );
}

export function ExplorePanel({
  place,
  onEvaluate,
  onMethod,
  onCenter,
}: {
  place: string;
  onEvaluate: () => void;
  onMethod: () => void;
  onCenter: () => void;
}) {
  const [tab, setTab] = useState('Overview');
  const tabRefs = useRef<Array<HTMLButtonElement | null>>([]);
  const tabs = ['Overview', 'Cafés', 'POIs', 'Method'];
  return (
    <aside className="detail-panel">
      <div className="detail-scroll">
        <div className="eyebrow">
          <MapPin size={14} /> Selected location
        </div>
        <div className="detail-title">
          <h2>{place}</h2>
          <span className="chip">Casablanca</span>
        </div>
        <p className="muted small">
          Approximate place center. Panning and reset change the view only.
        </p>
        <button className="text-button" onClick={onCenter}>
          Center on place
        </button>
        <Notice>
          <strong>Provisional study boundary.</strong> No authoritative Commune
          de Casablanca geometry has been verified. Place names are approximate
          navigation centers, not official neighborhood polygons.
        </Notice>
        <div className="tabs" role="tablist" aria-label="Area details">
          {tabs.map((item, index) => (
            <button
              role="tab"
              id={`area-tab-${index}`}
              aria-controls="area-tab-panel"
              tabIndex={tab === item ? 0 : -1}
              ref={(element) => {
                tabRefs.current[index] = element;
              }}
              onKeyDown={(event) => {
                let next = index;
                if (event.key === 'ArrowRight')
                  next = (index + 1) % tabs.length;
                else if (event.key === 'ArrowLeft')
                  next = (index + tabs.length - 1) % tabs.length;
                else if (event.key === 'Home') next = 0;
                else if (event.key === 'End') next = tabs.length - 1;
                else return;
                event.preventDefault();
                setTab(tabs[next]);
                tabRefs.current[next]?.focus();
              }}
              aria-selected={tab === item}
              key={item}
              className={tab === item ? 'selected' : ''}
              onClick={() => setTab(item)}
            >
              {item}
            </button>
          ))}
        </div>
        <div
          role="tabpanel"
          id="area-tab-panel"
          aria-labelledby={`area-tab-${tabs.indexOf(tab)}`}
        >
          {tab === 'Overview' && (
            <>
              <div className="empty-score">
                <div className="score-ring">—</div>
                <div>
                  <strong>Exploratory opportunity</strong>
                  <p>
                    Indicator definitions and verified data are required before
                    scores can be shown.
                  </p>
                </div>
              </div>
              <div className="metric-grid">
                {['Cafés within 500 m', 'Café density', 'Transit stops'].map(
                  (label) => (
                    <div key={label}>
                      <span>{label}</span>
                      <strong>—</strong>
                    </div>
                  ),
                )}
              </div>
              <h3 className="section-label">Indicator contributions</h3>
              {[
                'Accessibility',
                'Demand proxy',
                'Competition pressure',
                'Saturation',
              ].map((label) => (
                <div className="indicator-row" key={label}>
                  <span>{label}</span>
                  <i />
                  <b>—</b>
                </div>
              ))}
              <h3 className="section-label">Nearby points of interest</h3>
              {[
                'Restaurants',
                'Educational institutions',
                'Offices & commercial',
                'Public transport',
              ].map((label) => (
                <div className="poi-row" key={label}>
                  <span>
                    <i />
                    {label}
                  </span>
                  <b>—</b>
                </div>
              ))}
            </>
          )}
          {tab === 'Cafés' && (
            <div className="empty-inline">
              <Coffee size={22} />
              <strong>No café dataset connected</strong>
              <p>
                Verified café records will appear here when a source is
                available.
              </p>
            </div>
          )}
          {tab === 'POIs' && (
            <div className="empty-inline">
              <MapPin size={22} />
              <strong>No POI layers connected</strong>
              <p>Transport, education and commercial layers are planned.</p>
            </div>
          )}
          {tab === 'Method' && (
            <div className="empty-inline">
              <Info size={22} />
              <strong>Methodology</strong>
              <p>
                Indicators will include sources, definitions and limitations.
              </p>
              <button className="text-button" onClick={onMethod}>
                Read methodology <ArrowRight size={14} />
              </button>
            </div>
          )}
          <Notice>
            <strong>Data status.</strong> No verified spatial indicators are
            available yet. Dashes indicate missing data.
          </Notice>
        </div>
      </div>
      <div className="panel-footer">
        <button className="primary-button" onClick={onEvaluate}>
          <Crosshair size={16} /> Evaluate this area
        </button>
      </div>
    </aside>
  );
}

export function EvaluatePanel({
  editor,
  onChange,
  onSave,
  onCenter,
}: {
  editor: Editor;
  onChange: (editor: Editor) => void;
  onSave: (mode: 'save' | 'copy') => void;
  onCenter: () => void;
}) {
  const point = parseCoordinates(editor.latitude, editor.longitude);
  const hasInput = !!(editor.latitude || editor.longitude);
  return (
    <aside className="evaluate-panel">
      <div className="eyebrow">
        <Crosshair size={15} />{' '}
        {editor.editingId ? 'Editing saved draft' : 'New candidate draft'}
      </div>
      <h2>{editor.editingId ? 'Edit candidate' : 'Evaluate a location'}</h2>
      <p className="muted">
        Choose a point on the map and set the radius for a future analysis.
      </p>
      <label className="field-label" htmlFor="candidate-name">
        Location name
      </label>
      <input
        id="candidate-name"
        className="field-input"
        placeholder="Name this candidate"
        value={editor.name}
        onChange={(e) => onChange({ ...editor, name: e.target.value })}
      />
      <div className="field-label">Analysis radius</div>
      <div className="radius-options">
        {[
          [300, 'Walkable block scale'],
          [500, 'Neighborhood scale'],
          [1000, 'District scale'],
        ].map(([value, description]) => (
          <button
            key={value}
            className={editor.radius === value ? 'chosen' : ''}
            onClick={() => onChange({ ...editor, radius: Number(value) })}
            aria-pressed={editor.radius === value}
          >
            <span className="radio-dot" />
            <span>
              <strong>{value} m</strong>
              <small>{description}</small>
            </span>
            {editor.radius === value && <Check size={16} />}
          </button>
        ))}
      </div>
      <div className="field-label">Business type</div>
      <div className="field-input static-field">
        <Coffee size={16} /> Café <span className="chip">V1</span>
      </div>
      <div className="field-label">Selected point</div>
      <div className="coordinate-fields">
        <label>
          Latitude
          <input
            className="field-input"
            inputMode="decimal"
            value={editor.latitude}
            aria-invalid={hasInput && !point}
            aria-describedby="coordinate-help"
            onChange={(e) => onChange({ ...editor, latitude: e.target.value })}
          />
        </label>
        <label>
          Longitude
          <input
            className="field-input"
            inputMode="decimal"
            value={editor.longitude}
            aria-invalid={hasInput && !point}
            aria-describedby="coordinate-help"
            onChange={(e) => onChange({ ...editor, longitude: e.target.value })}
          />
        </label>
      </div>
      <p id="coordinate-help" className="muted small" role="status">
        {hasInput && !point
          ? 'Enter latitude from −90 to 90 and longitude from −180 to 180.'
          : 'Click the map or enter decimal degrees.'}
      </p>
      <button className="text-button" disabled={!point} onClick={onCenter}>
        Center on coordinates
      </button>
      <div className="notice info-notice">
        <Info size={16} />
        <div>
          Analysis is not available until verified datasets and methods are
          ready. The Casablanca study boundary is provisional, and place names
          are approximate centers. You can save this candidate locally.
        </div>
      </div>
      <button
        className="primary-button"
        disabled={!point}
        onClick={() => onSave('save')}
      >
        <Bookmark size={16} />{' '}
        {editor.editingId ? 'Save changes' : 'Save new draft'}
      </button>
      {editor.editingId && (
        <button
          className="secondary-button save-copy"
          disabled={!point}
          onClick={() => onSave('copy')}
        >
          Save as new draft
        </button>
      )}
    </aside>
  );
}

type WorkspaceProps = {
  screen: Exclude<Screen, 'Explore' | 'Evaluate'>;
  drafts: Draft[];
  compareIds: string[];
  onCompareIds: (ids: string[]) => void;
  onNavigate: (screen: Screen) => void;
  onOpen: (draft: Draft) => void;
  onPin: (id: string) => void;
  onRemove: (id: string) => void;
  onNew: () => void;
};

export function WorkspaceScreen({
  screen,
  drafts,
  compareIds,
  onCompareIds,
  onNavigate,
  onOpen,
  onPin,
  onRemove,
  onNew,
}: WorkspaceProps) {
  const [filter, setFilter] = useState<'All' | 'Pinned'>('All');
  function toggleCompare(id: string) {
    onCompareIds(
      compareIds.includes(id)
        ? compareIds.filter((x) => x !== id)
        : [...compareIds, id].slice(0, 3),
    );
  }
  if (screen === 'Data & methodology')
    return (
      <article className="method-page">
        <div className="eyebrow">Reference</div>
        <h1>Data & methodology</h1>
        <p className="lead">
          How BLASA will describe spatial indicators, their sources and their
          limitations.
        </p>
        <Notice>
          <strong>Data readiness.</strong> Local OSM candidate layers have been
          prepared, but no analysis layers are connected to the app. Their
          coverage is incomplete; they are not a verified business register or a
          measure of demand. No opportunity score is calculated.
        </Notice>
        <h2>Decision support</h2>
        <p>
          BLASA is designed to help compare candidate locations using consistent
          spatial methods. Indicators describe mapped conditions and cannot
          predict business success.
        </p>
        <h2>Study area</h2>
        <p>
          The intended study area is the Commune de Casablanca, but its boundary
          remains provisional because no authoritative reusable geometry has
          been verified. Map place names indicate approximate navigation
          centers, not official administrative polygons.
        </p>
        <h2>Planned indicators</h2>
        <div className="method-list">
          {[
            [
              'Accessibility',
              'Walking access and proximity to public transport.',
            ],
            [
              'Demand proxy',
              'Residential, office and education context within the selected radius.',
            ],
            [
              'Competition pressure',
              'Nearby cafés and their format, where reliable records exist.',
            ],
            [
              'Saturation',
              'Café presence relative to an appropriate population measure.',
            ],
          ].map(([title, text]) => (
            <div key={title}>
              <strong>{title}</strong>
              <span>{text}</span>
            </div>
          ))}
        </div>
        <h2>Sources</h2>
        <div className="source-table">
          <div>
            <strong>Layer</strong>
            <strong>Status</strong>
          </div>
          {[
            {
              name: 'Geographic basemap · OpenFreeMap / OpenStreetMap',
              status: 'Connected',
            },
            {
              name: 'OpenStreetMap café candidates',
              status: 'Prepared offline',
            },
            {
              name: 'OpenStreetMap points of interest',
              status: 'Prepared offline',
            },
            {
              name: 'OpenStreetMap public transport candidates',
              status: 'Prepared offline',
            },
            { name: 'Population', status: 'Not sourced' },
            {
              name: 'Authoritative administrative boundaries',
              status: 'Unverified',
            },
          ].map(({ name, status }) => (
            <div key={name}>
              <span>{name}</span>
              <span className="chip">{status}</span>
            </div>
          ))}
        </div>
        <p className="muted small">
          OSM-derived data: © OpenStreetMap contributors · Open Database License
          (ODbL) 1.0. See{' '}
          <a
            href="https://www.openstreetmap.org/copyright"
            target="_blank"
            rel="noreferrer"
          >
            OpenStreetMap copyright and license information
          </a>
          .
        </p>
        <h2>Limitations</h2>
        <p>
          OSM features are mapped representations and may be incomplete or
          duplicated; they are not verified business totals or demand. Future
          indicators must document their source, date, geographic coverage,
          units and method version. Candidate radii are geometric buffers and do
          not represent walking routes.
        </p>
      </article>
    );
  if (screen === 'Saved')
    return (
      <section className="list-page">
        <div className="page-heading">
          <div>
            <div className="eyebrow">Local drafts · {drafts.length}</div>
            <h1>Your shortlist</h1>
          </div>
          <div className="heading-actions">
            <button
              className="secondary-button"
              onClick={() => setFilter(filter === 'All' ? 'Pinned' : 'All')}
            >
              {filter === 'All' ? 'Show pinned' : 'Show all'}
            </button>
            <button
              className="secondary-button"
              onClick={() => onNavigate('Compare')}
            >
              <Columns2 size={16} /> Compare {compareIds.length}
            </button>
            <button className="primary-button" onClick={onNew}>
              <Plus size={16} /> New draft
            </button>
          </div>
        </div>
        <p className="muted">
          Candidate drafts are stored in this browser. Select up to three for
          comparison.
        </p>
        <div className="draft-list">
          {drafts
            .filter((d) => filter === 'All' || d.pinned)
            .map((d) => (
              <div className="draft-row" key={d.id}>
                <input
                  type="checkbox"
                  aria-label={`Select ${d.name} for comparison`}
                  checked={compareIds.includes(d.id)}
                  disabled={
                    compareIds.length >= 3 && !compareIds.includes(d.id)
                  }
                  onChange={() => toggleCompare(d.id)}
                />
                <button className="draft-title" onClick={() => onOpen(d)}>
                  <strong>{d.name}</strong>
                  <small>
                    Café · {d.radius} m · {d.point.lat.toFixed(4)},{' '}
                    {d.point.lng.toFixed(4)}
                  </small>
                </button>
                <button
                  className="icon-button"
                  title={d.pinned ? 'Unpin' : 'Pin'}
                  aria-label={d.pinned ? 'Unpin draft' : 'Pin draft'}
                  onClick={() => onPin(d.id)}
                >
                  <Bookmark
                    size={16}
                    fill={d.pinned ? 'currentColor' : 'none'}
                  />
                </button>
                <button
                  className="icon-button"
                  aria-label="Delete draft"
                  onClick={() => {
                    if (window.confirm('Delete this local draft?'))
                      onRemove(d.id);
                  }}
                >
                  <Trash2 size={16} />
                </button>
              </div>
            ))}
          {!drafts.filter((d) => filter === 'All' || d.pinned).length && (
            <div className="empty-state">
              <Bookmark size={28} />
              <h2>No saved drafts</h2>
              <p>
                Choose a candidate on the map and save it to build your
                shortlist.
              </p>
              <button className="primary-button" onClick={onNew}>
                Evaluate a location
              </button>
            </div>
          )}
        </div>
      </section>
    );
  const selected = compareIds
    .map((id) => drafts.find((d) => d.id === id))
    .filter((d): d is Draft => !!d);
  const remaining = drafts.filter((d) => !compareIds.includes(d.id));
  return (
    <section className="list-page">
      <div className="page-heading">
        <div>
          <div className="eyebrow">
            Comparison set · {selected.length} locations
          </div>
          <h1>Compare locations</h1>
        </div>
        <button
          className="secondary-button"
          onClick={() => onNavigate('Saved')}
        >
          <Bookmark size={16} /> Saved drafts
        </button>
      </div>
      <p className="muted">
        Select two or three candidates. Comparable analysis will require a
        consistent radius and data snapshot.
      </p>
      {hasRadiusMismatch(selected) && (
        <Notice>
          <strong>Different radii.</strong> These candidates cover different
          areas. Metadata can be viewed together, but analytical metrics would
          not be directly comparable. Select matching radii before comparing
          results.
        </Notice>
      )}
      <div className="compare-grid">
        {selected.map((d) => (
          <div className="compare-card" key={d.id}>
            <div className="compare-icon">
              <MapPin size={24} />
            </div>
            <h2>{d.name}</h2>
            <div className="poi-row">
              <span>Radius</span>
              <b>{d.radius} m</b>
            </div>
            <div className="poi-row">
              <span>Coordinates</span>
              <b>
                {d.point.lat.toFixed(4)}, {d.point.lng.toFixed(4)}
              </b>
            </div>
            <div className="poi-row">
              <span>Score</span>
              <b>—</b>
            </div>
            <div className="heading-actions">
              <button className="secondary-button" onClick={() => onOpen(d)}>
                Open
              </button>
              <button
                className="text-button"
                onClick={() => toggleCompare(d.id)}
              >
                Remove
              </button>
            </div>
          </div>
        ))}
        {selected.length < 3 && (
          <div className="add-card">
            <Plus size={22} />
            <strong>Add a saved draft</strong>
            {remaining.length ? (
              <select
                className="field-input"
                aria-label="Choose a saved draft to compare"
                value=""
                onChange={(e) =>
                  onCompareIds([...compareIds, e.target.value].slice(0, 3))
                }
              >
                <option value="">Choose a candidate</option>
                {remaining.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name}
                  </option>
                ))}
              </select>
            ) : (
              <button className="text-button" onClick={onNew}>
                Create a candidate <ArrowRight size={14} />
              </button>
            )}
          </div>
        )}
      </div>
      <Notice>
        Scores are unavailable until verified datasets and an analysis method
        are connected.
      </Notice>
    </section>
  );
}
