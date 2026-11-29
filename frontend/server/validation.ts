import { z } from "zod";
import { decimalPlaces, integerDigits, isNegative, isPositive, parseDec, formatDec } from "./decimal.js";
import { fail } from "./errors.js";

const password = z.string().min(10, "Password must be at least 10 characters").max(72)
  .refine((v) => new TextEncoder().encode(v).length <= 72, "Password must be at most 72 UTF-8 bytes");
const email = z.email("Enter a valid email address").transform((v) => v.trim().toLowerCase());
const isoDate = z.iso.date();
const optionalText = (max?: number) => (max ? z.string().max(max) : z.string()).nullish().transform((v) => v ?? null);

function decimal(opts: { maxDigits: number; places: number; min: "positive" | "non-negative" }) {
  return z.union([z.string(), z.number()]).transform((value, ctx) => {
    const d = parseDec(value);
    if (!d) { ctx.addIssue({ code: "custom", message: "must be a number" }); return z.NEVER; }
    if (opts.min === "positive" ? !isPositive(d) : isNegative(d)) {
      ctx.addIssue({ code: "custom", message: opts.min === "positive" ? "must be greater than 0" : "must be 0 or more" });
      return z.NEVER;
    }
    const places = decimalPlaces(d);
    if (places > opts.places || integerDigits(d) + Math.max(places, 0) > opts.maxDigits) {
      ctx.addIssue({ code: "custom", message: `must have at most ${opts.maxDigits} digits and ${opts.places} decimal places` });
      return z.NEVER;
    }
    return formatDec(d);
  });
}

export const SignupIn = z.object({
  organization_name: z.string().trim().min(2).max(200),
  full_name: z.string().trim().min(1).max(200),
  email,
  password,
});

export const LoginIn = z.object({ email, password: z.string() });

export const UserCreate = z.object({
  full_name: z.string().trim().min(1).max(200),
  email,
  password,
  role: z.enum(["admin", "manager", "engineer", "reviewer", "viewer"]).default("engineer"),
});

export const ProjectCreate = z.object({
  name: z.string().min(1).max(200),
  code: z.string().min(1).max(80),
  description: optionalText(),
  location: optionalText(300),
  start_date: isoDate.nullish().transform((v) => v || null),
  end_date: isoDate.nullish().transform((v) => v || null),
}).refine((v) => !(v.start_date && v.end_date && v.end_date < v.start_date), "end_date must be on or after start_date");

export const BOQCreate = z.object({
  item_code: z.string().min(1).max(80),
  description: z.string().min(1).max(500),
  unit: z.string().min(1).max(30),
  planned_quantity: decimal({ maxDigits: 18, places: 4, min: "positive" }),
  unit_rate: decimal({ maxDigits: 18, places: 2, min: "non-negative" }).default("0"),
});

export const SiteRecordCreate = z.object({
  record_date: isoDate,
  weather: optionalText(120),
  workforce_count: z.coerce.number().int().min(0).max(100000).default(0),
  work_performed: z.string().min(1),
  issues: optionalText(),
});

export const MeasurementCreate = z.object({
  boq_item_id: z.uuid(),
  measured_on: isoDate,
  dimensions: z.record(z.string(), z.union([z.string(), z.number()])).refine((v) => Object.keys(v).length >= 1, "Provide at least one dimension"),
  location: optionalText(300),
  description: optionalText(),
});

export const CommentCreate = z.object({ body: z.string().min(1).max(5000) });

export const BillCreate = z.object({
  bill_number: z.string().min(1).max(80),
  period_start: isoDate,
  period_end: isoDate,
}).refine((v) => v.period_end >= v.period_start, "period_end must be on or after period_start");

/** Parse a JSON request body, returning a readable 422 message on failure. */
export async function parseBody<T extends z.ZodType>(req: Request, schema: T): Promise<z.output<T>> {
  let raw: unknown;
  try { raw = await req.json(); } catch { fail(422, "Request body must be valid JSON"); }
  const result = schema.safeParse(raw);
  if (!result.success) {
    const issue = result.error.issues[0];
    const field = issue.path.join(".");
    fail(422, field ? `${field.replace(/_/g, " ")}: ${issue.message}` : issue.message);
  }
  return result.data!;
}
