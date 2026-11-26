import { getContext, setContext, type Component } from 'svelte';

export type ChartConfig = {
  [k in string]: {
    label?: string;
    icon?: Component;
    color?: string;
  };
};

type ChartContextValue = {
  config: ChartConfig;
};

const chartContextKey = Symbol('chart-context');

export function setChartContext(value: ChartContextValue) {
  return setContext(chartContextKey, value);
}

export function useChart() {
  return getContext<ChartContextValue>(chartContextKey);
}
