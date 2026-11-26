<script lang="ts">
  import '../app.css';
  import { onMount } from 'svelte';
  import type { Snippet } from 'svelte';
  import { page } from '$app/stores';
  import { goto } from '$app/navigation';
  import { Menu } from '@lucide/svelte';
  import Sidebar from '$lib/components/layout/sidebar.svelte';
  import ThemeSwitcher from '$lib/components/layout/theme-switcher.svelte';
  import UserMenu from '$lib/components/layout/user-menu.svelte';
  import { initTheme } from '$lib/theme';
  import { api } from '$lib/api/client';
  import { applyBootstrap, currentActor } from '$lib/stores/session';
  import { authReady, restoreSession } from '$lib/stores/auth';
  import { APP_NAME } from '$lib/constants/labels';
  import { accessLabelFor, canAccessPath } from '$lib/constants/access';

  let { children }: { children: Snippet } = $props();
  let mobileOpen = $state(false);
  let bootstrapError = $state('');
  let bootstrapped = $state(false);
  let unauthorized = $derived(
    !!$currentActor && !canAccessPath($currentActor.role, $page.url.pathname)
  );
  let deniedLabel = $derived(accessLabelFor($page.url.pathname));

  onMount(async () => {
    initTheme();
    await restoreSession();
  });

  async function loadBootstrap() {
    try {
      applyBootstrap(await api.bootstrap());
      bootstrapped = true;
      bootstrapError = '';
    } catch (error) {
      bootstrapError = error instanceof Error ? error.message : 'Gagal memuat master data.';
    }
  }

  $effect(() => {
    if (!$authReady) return;
    const path = $page.url.pathname;
    const publicPaths = ['/login', '/user-guide'];
    if (!$currentActor && !publicPaths.includes(path)) {
      void goto('/login');
      return;
    }
    if ($currentActor && path === '/login') {
      void goto('/');
      return;
    }
    if ($currentActor && !bootstrapped) {
      void loadBootstrap();
    }
  });
</script>

{#if $page.url.pathname === '/login'}
  <div class="min-h-screen">
    {@render children()}
    <div class="fixed right-4 top-4 z-30">
      <ThemeSwitcher />
    </div>
  </div>
{:else if !$authReady}
  <div class="flex min-h-screen items-center justify-center">
    <div class="nb-card px-6 py-4 font-mono text-xs font-bold uppercase">Memeriksa sesi…</div>
  </div>
{:else if !$currentActor && $page.url.pathname === '/user-guide'}
  <div class="min-h-screen">
    {@render children()}
    <div class="fixed right-4 top-4 z-30">
      <ThemeSwitcher />
    </div>
  </div>
{:else if !$currentActor}
  <div class="flex min-h-screen items-center justify-center">
    <div class="nb-card px-6 py-4 font-mono text-xs font-bold uppercase">Mengalihkan ke login…</div>
  </div>
{:else}
  <div class="min-h-screen">
    <Sidebar open={mobileOpen} onclose={() => (mobileOpen = false)} />

    <div class="flex min-h-screen min-w-0 flex-col md:pl-72">
      <header class="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 border-b-app bg-surface px-4 py-3">
        <div class="flex items-center gap-3">
          <button
            class="rounded border-app bg-primary p-2 shadow-nbsm md:hidden"
            onclick={() => (mobileOpen = true)}
            aria-label="Buka menu"
          >
            <Menu size={18} />
          </button>
          <div>
            <div class="nb-kicker">Ruang kerja</div>
            <div class="font-mono text-sm font-bold uppercase tracking-[0.12em]">{APP_NAME}</div>
          </div>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          <ThemeSwitcher />
          <UserMenu />
        </div>
      </header>

      {#if bootstrapError}
        <div class="border-b-app bg-destructive px-4 py-2 font-mono text-xs font-bold">
          {bootstrapError}
        </div>
      {/if}

      <main class="mx-auto w-full max-w-[1600px] flex-1 p-4 md:p-6">
        {#if unauthorized}
          <div class="nb-card mx-auto mt-6 max-w-2xl p-6">
            <div class="nb-kicker">Akses terbatas</div>
            <h1 class="mt-2 text-3xl">Halaman ini tidak tersedia untuk akun Anda</h1>
            <p class="mt-3 text-sm leading-relaxed text-muted-foreground">
              Menu {deniedLabel} hanya dapat dibuka oleh peran yang berwenang. Menu yang tampil di
              samping sudah disesuaikan dengan peran akun Anda.
            </p>
            <a
              href="/"
              class="mt-5 inline-flex h-10 items-center rounded border-app bg-primary px-4 font-mono text-xs font-bold uppercase shadow-nbsm"
            >
              Kembali ke dashboard
            </a>
          </div>
        {:else}
          {@render children()}
        {/if}
      </main>

      <footer class="border-t-app bg-surface px-4 py-3 font-mono text-[10px] text-muted-foreground md:px-6">
        MATA SIDIK · data periode aktif
      </footer>
    </div>
  </div>
{/if}
