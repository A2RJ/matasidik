import tailwindcss from 'tailwindcss';
import autoprefixer from 'autoprefixer';

/**
 * LayerChart ships component CSS wrapped in `@layer base`. Tailwind 3 errors
 * when it sees `@layer` in a file without `@tailwind base` (typically a
 * dependency's component-scoped style). Unwrap those dependency layers before
 * Tailwind runs; the inner CSS still lands in the component.
 */
const unwrapLayerChartStyles = {
  postcssPlugin: 'unwrap-layerchart-layer',
  Once(root, { result }) {
    const from = result.opts.from ?? '';
    if (!from.includes('/node_modules/layerchart/')) return;
    root.walkAtRules('layer', (rule) => {
      rule.replaceWith(...rule.nodes);
    });
  }
};

export default {
  plugins: [unwrapLayerChartStyles, tailwindcss(), autoprefixer()]
};
