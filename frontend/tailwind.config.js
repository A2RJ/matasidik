/** @type {import('tailwindcss').Config} */
export default {
  content: ['./src/**/*.{html,js,svelte,ts}'],
  theme: {
    extend: {
      colors: {
        background: 'var(--app-bg)',
        foreground: 'var(--app-text)',
        surface: 'var(--app-surface)',
        card: 'var(--app-card)',
        border: 'var(--app-border-strong)',
        input: 'var(--app-border-strong)',
        ring: 'var(--app-focus-color)',
        primary: {
          DEFAULT: 'var(--app-primary)',
          foreground: 'var(--app-primary-contrast)',
          soft: 'var(--app-primary-soft)'
        },
        secondary: {
          DEFAULT: 'var(--app-secondary)',
          foreground: 'var(--app-secondary-contrast)'
        },
        accent: {
          DEFAULT: 'var(--app-info)',
          foreground: 'var(--app-info-contrast)'
        },
        destructive: {
          DEFAULT: 'var(--app-danger)',
          foreground: 'var(--app-danger-contrast)',
          surface: 'var(--app-danger-surface)',
          text: 'var(--app-danger-text)'
        },
        info: {
          DEFAULT: 'var(--app-info)',
          foreground: 'var(--app-info-contrast)',
          surface: 'var(--app-info-surface)',
          text: 'var(--app-info-text)'
        },
        success: {
          DEFAULT: 'var(--app-success)',
          foreground: 'var(--app-success-contrast)',
          surface: 'var(--app-success-surface)',
          text: 'var(--app-success-text)'
        },
        warning: {
          DEFAULT: 'var(--app-warning)',
          foreground: 'var(--app-warning-contrast)',
          surface: 'var(--app-warning-surface)',
          text: 'var(--app-warning-text)'
        },
        muted: {
          DEFAULT: 'var(--app-muted)',
          foreground: 'var(--app-text-muted)'
        },
        inverted: {
          DEFAULT: 'var(--app-inverted)',
          foreground: 'var(--app-inverted-foreground)'
        },
        overlay: 'var(--app-overlay)',
        'overlay-soft': 'var(--app-overlay-soft)'
      },
      fontFamily: {
        sans: ['var(--app-font-body)'],
        mono: ['var(--app-font-mono)'],
        heading: ['var(--app-font-heading)']
      },
      boxShadow: {
        nb: 'var(--app-card-shadow)',
        nbsm: 'var(--app-control-shadow)',
        nblg: 'var(--app-raised-shadow)',
        modal: 'var(--app-modal-shadow)'
      },
      borderRadius: {
        DEFAULT: 'var(--app-radius-control)',
        sm: 'var(--app-radius-control)',
        md: 'var(--app-radius-control)',
        lg: 'var(--app-radius-card)',
        xl: 'var(--app-radius-page)'
      }
    }
  },
  plugins: []
};
