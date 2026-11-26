<script lang="ts">
  import type { Snippet } from 'svelte';
  import { cn } from '$lib/utils';

  let {
    label,
    value,
    hint = '',
    tone = 'primary',
    icon
  }: {
    label: string;
    value: string;
    hint?: string;
    tone?: 'primary' | 'secondary' | 'success' | 'warning' | 'danger' | 'muted';
    icon?: Snippet;
  } = $props();

  const toneClass = $derived({
    primary: 'stat-tone-primary',
    secondary: 'stat-tone-secondary',
    success: 'stat-tone-success',
    warning: 'stat-tone-warning',
    danger: 'stat-tone-danger',
    muted: 'stat-tone-muted'
  }[tone]);
</script>

<div class={cn('app-stat-card rounded border-app p-4 shadow-nb', toneClass)}>
  <div class="flex items-start justify-between gap-2">
    <div class="font-mono text-[10px] font-bold uppercase tracking-[0.12em]">{label}</div>
    {#if icon}<div class="rounded border-app bg-card p-1 text-foreground">{@render icon()}</div>{/if}
  </div>
  <div class="mt-3 text-3xl font-bold leading-none">{value}</div>
  {#if hint}<div class="mt-2 font-mono text-[10px] leading-relaxed opacity-75">{hint}</div>{/if}
</div>
