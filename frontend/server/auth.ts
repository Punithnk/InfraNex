import { getStore } from "@netlify/blobs";
import bcrypt from "bcryptjs";
import { eq } from "drizzle-orm";
import { jwtVerify, SignJWT } from "jose";
import { db } from "../db/index.js";
import { users } from "../db/schema.js";
import { fail } from "./errors.js";

export type Role = "admin" | "manager" | "engineer" | "reviewer" | "viewer";
export type User = typeof users.$inferSelect;

const TOKEN_TTL_MINUTES = Number(process.env.ACCESS_TOKEN_EXPIRE_MINUTES) || 60;
let secretPromise: Promise<Uint8Array> | null = null;

/**
 * Signing key for access tokens. Uses JWT_SECRET_KEY when it is configured; otherwise a random key is
 * generated once and kept in Netlify Blobs so every server instance and deploy signs with the same key.
 */
function signingKey(): Promise<Uint8Array> {
  if (!secretPromise) {
    secretPromise = (async () => {
      const configured = process.env.JWT_SECRET_KEY;
      if (configured && configured.length >= 32) return new TextEncoder().encode(configured);
      const store = getStore("infranex-config");
      let secret = await store.get("jwt-secret", { type: "text" });
      if (!secret) {
        const bytes = crypto.getRandomValues(new Uint8Array(48));
        const generated = Buffer.from(bytes).toString("base64url");
        await store.set("jwt-secret", generated, { onlyIfNew: true });
        secret = (await store.get("jwt-secret", { type: "text", consistency: "strong" })) || generated;
      }
      return new TextEncoder().encode(secret);
    })().catch((err) => { secretPromise = null; throw err; });
  }
  return secretPromise;
}

export const hashPassword = (password: string) => bcrypt.hash(password, 12);

export async function verifyPassword(password: string, hash: string): Promise<boolean> {
  try { return await bcrypt.compare(password, hash); } catch { return false; }
}

export async function createAccessToken(user: User): Promise<string> {
  return new SignJWT({ org: user.organizationId })
    .setProtectedHeader({ alg: "HS256" })
    .setSubject(user.id)
    .setIssuedAt()
    .setExpirationTime(`${TOKEN_TTL_MINUTES}m`)
    .sign(await signingKey());
}

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
export const isUuid = (value: unknown): value is string => typeof value === "string" && UUID_RE.test(value);

export async function currentUser(authorization: string | undefined): Promise<User> {
  const bearer = { "WWW-Authenticate": "Bearer" };
  const match = authorization?.match(/^Bearer\s+(.+)$/i);
  if (!match) fail(401, "Authentication required", bearer);
  let payload;
  try {
    ({ payload } = await jwtVerify(match![1], await signingKey(), { algorithms: ["HS256"] }));
  } catch {
    fail(401, "Invalid or expired access token", bearer);
  }
  if (!isUuid(payload!.sub) || !isUuid(payload!.org)) fail(401, "Invalid access token");
  const [user] = await db.select().from(users).where(eq(users.id, payload!.sub!)).limit(1);
  if (!user || !user.isActive || user.organizationId !== payload!.org) fail(401, "Invalid or inactive user");
  return user;
}

export function requireRole(user: User, ...roles: Role[]) {
  if (!roles.includes(user.role)) fail(403, "Insufficient role");
}

export function publicUser(user: User) {
  return { id: user.id, organization_id: user.organizationId, full_name: user.fullName, email: user.email, role: user.role, is_active: user.isActive };
}
