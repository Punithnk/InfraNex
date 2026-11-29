import { Dec, formatDec, integerDigits, isPositive, mul, parseDec, quantize } from "./decimal.js";
import { fail } from "./errors.js";

/** Quantity is the product of positive dimensions (e.g. length × width × count). */
export function calculateQuantity(dimensions: Record<string, unknown>): string {
  const entries = Object.entries(dimensions || {});
  if (entries.length === 0 || entries.length > 8) fail(422, "Provide between 1 and 8 dimensions");
  let quantity: Dec = { n: 1n, s: 0 };
  for (const [name, value] of entries) {
    if (!name || name.length > 50) fail(422, "Dimension names must contain 1-50 characters");
    const factor = parseDec(value);
    if (!factor) fail(422, `Dimension '${name}' must be numeric`);
    if (!isPositive(factor!) || integerDigits(factor!) > 14) {
      fail(422, `Dimension '${name}' must be positive, finite, and within supported precision`);
    }
    quantity = mul(quantity, factor!);
  }
  const rounded = quantize(quantity, 4);
  if (!isPositive(rounded) || integerDigits(rounded) > 14) {
    fail(422, "Calculated quantity must fit the supported 18,4 decimal range");
  }
  return formatDec(rounded);
}
