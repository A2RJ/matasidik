import { browser } from '$app/environment';
import { derived, get, writable } from 'svelte/store';

export type ThemeId = 'neobrutalism' | 'astryx';
export type ThemeMode = 'light' | 'dark' | 'system';
export type ResolvedMode = 'light' | 'dark';

export const THEME_KEY = 'matasidik.theme.v1';
export const MODE_KEY = 'matasidik.mode.v1';

const DEFAULT_THEME: ThemeId = 'neobrutalism';
const DEFAULT_MODE: ThemeMode = 'system';

function safeGet(key: string): string | null {
  if (!browser) return null;
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

function safeSet(key: string, value: string) {
  if (!browser) return;
  try {
    window.localStorage.setItem(key, value);
  } catch {
    // Private mode / storage blocked: keep the in-memory preference.
  }
}

function readTheme(): ThemeId {
  return safeGet(THEME_KEY) === 'astryx' ? 'astryx' : DEFAULT_THEME;
}

function readMode(): ThemeMode {
  const value = safeGet(MODE_KEY);
  return value === 'light' || value === 'dark' || value === 'system' ? value : DEFAULT_MODE;
}

function readSystemDark(): boolean {
  if (!browser) return false;
  return window.matchMedia('(prefers-color-scheme: dark)').matches;
}

export const systemPrefersDark = writable<boolean>(readSystemDark());
export const theme = writable<ThemeId>(readTheme());
export const mode = writable<ThemeMode>(readMode());

export const resolvedMode = derived(
  [theme, mode, systemPrefersDark],
  ([$theme, $mode, $systemDark]): ResolvedMode => {
    if ($theme === 'neobrutalism') return 'light';
    if ($mode === 'system') return $systemDark ? 'dark' : 'light';
    return $mode;
  }
);

function currentResolved(): ResolvedMode {
  const themeId = get(theme);
  if (themeId === 'neobrutalism') return 'light';
  const modeValue = get(mode);
  if (modeValue === 'system') return get(systemPrefersDark) ? 'dark' : 'light';
  return modeValue;
}

function themeColor(themeId: ThemeId, resolved: ResolvedMode): string {
  if (themeId === 'neobrutalism') return '#FFDB33';
  return resolved === 'dark' ? '#6D9CFE' : '#0074E2';
}

export function applyTheme(themeId: ThemeId = get(theme), resolved: ResolvedMode = currentResolved()) {
  if (!browser) return;
  const root = document.documentElement;
  root.dataset.theme = themeId;
  root.dataset.mode = resolved;
  root.style.colorScheme = resolved;
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute('content', themeColor(themeId, resolved));
}

export function setTheme(value: ThemeId) {
  theme.set(value);
}

export function setMode(value: ThemeMode) {
  mode.set(value);
}

let initialized = false;

export function initTheme() {
  if (!browser || initialized) {
    applyTheme();
    return;
  }
  initialized = true;

  const media = window.matchMedia('(prefers-color-scheme: dark)');
  const onMediaChange = (event: MediaQueryListEvent) => {
    systemPrefersDark.set(event.matches);
  };
  media.addEventListener?.('change', onMediaChange);

  window.addEventListener('storage', (event) => {
    if (event.key === null || event.key === THEME_KEY) {
      theme.set(readTheme());
    }
    if (event.key === null || event.key === MODE_KEY) {
      mode.set(readMode());
    }
  });

  theme.subscribe((value) => {
    safeSet(THEME_KEY, value);
    applyTheme(value, currentResolved());
  });

  mode.subscribe((value) => {
    safeSet(MODE_KEY, value);
    applyTheme(get(theme), currentResolved());
  });

  systemPrefersDark.subscribe(() => {
    applyTheme(get(theme), currentResolved());
  });

  applyTheme();
}
