<script lang="ts">
  import type { Snippet } from 'svelte';
  import { cn } from '$lib/utils';
  import type { Tone } from '$lib/constants/enums';

  let {
    tone = 'neutral',
    class: className = '',
    children
  }: { tone?: Tone; class?: string; children: Snippet } = $props();

  const tones: Record<Tone, string> = {
    neutral: 'bg-muted text-muted-foreground',
    info: 'bg-info-surface text-info-text',
    success: 'bg-success-surface text-success-text',
    warning: 'bg-warning-surface text-warning-text',
    danger: 'bg-destructive-surface text-destructive-text',
    final: 'bg-primary text-primary-foreground',
    dark: 'bg-inverted text-inverted-foreground',
    slate: 'bg-muted text-muted-foreground'
  };
</script>

<span
  class={cn(
    'app-badge inline-flex items-center rounded border-app px-2 py-0.5',
    tones[tone],
    className
  )}
>
  {@render children()}
</span>
