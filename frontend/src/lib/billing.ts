export function toNumber(value: string | number | null | undefined): number {
  if (value === null || value === undefined || value === "") return 0;
  const parsed = typeof value === "number" ? value : Number(value);
  return Number.isFinite(parsed) ? parsed : 0;
}

export function formatCredits(value: string | number | null | undefined, digits = 2): string {
  return toNumber(value).toLocaleString("en-US", {
    minimumFractionDigits: 0,
    maximumFractionDigits: digits,
  });
}

export function formatUsd(value: string | number | null | undefined, digits = 6): string {
  return `$${toNumber(value).toFixed(digits)}`;
}

export function formatBdt(value: string | number | null | undefined): string {
  return `৳${toNumber(value).toLocaleString("en-US", { maximumFractionDigits: 2 })}`;
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}
