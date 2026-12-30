import { useEffect, useState, type RefObject } from 'react';
import { MapPin, Search } from 'lucide-react';
import { normalizePlace } from '../editor';
import { places } from '../types';

export function PlaceSearch({
  inputRef,
  onSelect,
}: {
  inputRef: RefObject<HTMLInputElement | null>;
  onSelect: (place: (typeof places)[number]) => void;
}) {
  const [query, setQuery] = useState('');
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  useEffect(() => {
    const shortcut = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        inputRef.current?.focus();
        setOpen(true);
      }
    };
    window.addEventListener('keydown', shortcut);
    return () => window.removeEventListener('keydown', shortcut);
  }, [inputRef]);
  const matches = places.filter((place) =>
    normalizePlace(place.name).includes(normalizePlace(query)),
  );
  function select(place: (typeof places)[number]) {
    setQuery('');
    setOpen(false);
    onSelect(place);
  }
  return (
    <div
      className="search-wrap"
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget)) setOpen(false);
      }}
    >
      <Search size={16} />
      <input
        ref={inputRef}
        value={query}
        placeholder="Search neighborhoods"
        aria-label="Search neighborhoods"
        role="combobox"
        aria-autocomplete="list"
        aria-expanded={open}
        aria-controls="place-results"
        aria-activedescendant={
          open && matches[active] ? `place-option-${active}` : undefined
        }
        onFocus={() => setOpen(true)}
        onClick={() => setOpen(true)}
        onChange={(event) => {
          setQuery(event.target.value);
          setActive(0);
          setOpen(true);
        }}
        onKeyDown={(event) => {
          if (event.key === 'Escape') {
            setOpen(false);
            event.stopPropagation();
          }
          if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
            event.preventDefault();
            setOpen(true);
            if (matches.length)
              setActive(
                (old) =>
                  (old +
                    (event.key === 'ArrowDown' ? 1 : -1) +
                    matches.length) %
                  matches.length,
              );
          }
          if (event.key === 'Enter' && open && matches[active]) {
            event.preventDefault();
            select(matches[active]);
          }
        }}
      />
      <kbd>⌘ K</kbd>
      <div
        id="place-results"
        role="listbox"
        aria-label="Neighborhoods"
        className="search-results"
        hidden={!open}
      >
        <div className="dropdown-label" aria-hidden="true">
          Map navigation
        </div>
        {matches.length ? (
          matches.map((place, index) => (
            <button
              key={place.name}
              id={`place-option-${index}`}
              role="option"
              aria-selected={index === active}
              tabIndex={-1}
              onMouseDown={(event) => event.preventDefault()}
              onClick={() => select(place)}
            >
              <MapPin size={15} />
              {place.name}
            </button>
          ))
        ) : (
          <p>No matching neighborhoods.</p>
        )}
      </div>
    </div>
  );
}
