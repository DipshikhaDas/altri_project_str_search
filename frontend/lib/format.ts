const usd = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 0,
});

const percent = new Intl.NumberFormat("en-US", {
  style: "percent",
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});

export function formatMoney(value: number): string {
  return usd.format(value);
}

export function formatPercent(value: number): string {
  return percent.format(value);
}

export function humanize(value: string): string {
  const text = value.replaceAll("_", " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

const settingLabels: Record<string, string> = {
  lake_mountain: "Lake & mountain",
  beach_coastal: "Beach & coastal",
};

export function formatSetting(setting: string): string {
  return settingLabels[setting] ?? humanize(setting);
}

export function formatScore(points: number): string {
  return points.toFixed(1);
}
