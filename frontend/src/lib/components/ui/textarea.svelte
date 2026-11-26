<script lang="ts">
  import { cn } from '$lib/utils';
  let {
    value = $bindable(''),
    placeholder = '',
    class: className = '',
    rows = 4,
    name = '',
    id = '',
    required = false,
    disabled = false
  }: {
    value?: string;
    placeholder?: string;
    class?: string;
    rows?: number;
    name?: string;
    id?: string;
    required?: boolean;
    disabled?: boolean;
  } = $props();
</script>

<textarea bind:value {placeholder} {rows} {name} {id} {required} {disabled} class={cn('nb-textarea', className)}></textarea>
