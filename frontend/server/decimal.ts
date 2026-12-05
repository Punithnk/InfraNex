// Exact decimal arithmetic on BigInt, mirroring the Python backend's Decimal behaviour.
export type Dec = { n: bigint; s: number }; // value = n / 10^s

const DEC_RE = /^[+-]?(\d+(\.\d*)?|\.\d+)(e[+-]?\d+)?$/i;

export function parseDec(input: unknown): Dec | null {
  if (typeof input === "number") {
    if (!Number.isFinite(input)) return null;
    input = String(input);
  }
  if (typeof input !== "string") return null;
  const str = input.trim();
  if (!DEC_RE.test(str)) return null;
  const [mantissa, expPart] = str.toLowerCase().split("e");
  const exp = expPart ? parseInt(expPart, 10) : 0;
  if (Math.abs(exp) > 1000) return null;
  const negative = mantissa.startsWith("-");
  const unsigned = mantissa.replace(/^[+-]/, "");
  const [whole, frac = ""] = unsigned.split(".");
  let n = BigInt((whole || "0") + frac);
  let s = frac.length - exp;
  if (s < 0) { n *= 10n ** BigInt(-s); s = 0; }
  return { n: negative ? -n : n, s };
}

export function mul(a: Dec, b: Dec): Dec {
  return { n: a.n * b.n, s: a.s + b.s };
}

export function add(a: Dec, b: Dec): Dec {
  const s = Math.max(a.s, b.s);
  return { n: a.n * 10n ** BigInt(s - a.s) + b.n * 10n ** BigInt(s - b.s), s };
}

/** Round to `scale` decimal places. */
export function quantize(d: Dec, scale: number, mode: "half_up" | "half_even" = "half_even"): Dec {
  if (d.s <= scale) return { n: d.n * 10n ** BigInt(scale - d.s), s: scale };
  const factor = 10n ** BigInt(d.s - scale);
  const negative = d.n < 0n;
  const abs = negative ? -d.n : d.n;
  let q = abs / factor;
  const r = abs % factor;
  const twice = r * 2n;
  if (twice > factor || (twice === factor && (mode === "half_up" || q % 2n === 1n))) q += 1n;
  return { n: negative ? -q : q, s: scale };
}

export function isPositive(d: Dec): boolean { return d.n > 0n; }
export function isNegative(d: Dec): boolean { return d.n < 0n; }

/** Number of digits left of the decimal point (0 for values below 1). */
export function integerDigits(d: Dec): number {
  const abs = d.n < 0n ? -d.n : d.n;
  const whole = abs / 10n ** BigInt(d.s);
  return whole === 0n ? 0 : whole.toString().length;
}

/** Decimal places after stripping trailing zeros. */
export function decimalPlaces(d: Dec): number {
  let { n, s } = d;
  while (s > 0 && n % 10n === 0n) { n /= 10n; s -= 1; }
  return s;
}

export function formatDec(d: Dec): string {
  const negative = d.n < 0n;
  const digits = (negative ? -d.n : d.n).toString().padStart(d.s + 1, "0");
  const whole = digits.slice(0, digits.length - d.s);
  const frac = d.s ? "." + digits.slice(digits.length - d.s) : "";
  return (negative ? "-" : "") + whole + frac;
}

export const ZERO: Dec = { n: 0n, s: 0 };
