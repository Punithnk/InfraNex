export class ApiError extends Error {
  constructor(public status: number, public detail: string, public headers: Record<string, string> = {}) {
    super(detail);
  }
}

export const fail = (status: number, detail: string, headers?: Record<string, string>): never => {
  throw new ApiError(status, detail, headers);
};

/** True when a database error (possibly wrapped by Drizzle) is a unique-constraint violation. */
export function isUniqueViolation(err: unknown): boolean {
  let current: any = err;
  for (let i = 0; i < 5 && current; i++) {
    if (current.code === "23505") return true;
    current = current.cause;
  }
  return false;
}
