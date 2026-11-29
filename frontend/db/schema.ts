import { boolean, date, index, integer, jsonb, numeric, pgEnum, pgTable, text, timestamp, unique, uuid, varchar } from "drizzle-orm/pg-core";

export const roleEnum = pgEnum("role", ["admin", "manager", "engineer", "reviewer", "viewer"]);
export const measurementStatusEnum = pgEnum("measurement_status", ["draft", "submitted", "approved", "correction_requested"]);

const id = () => uuid("id").primaryKey().defaultRandom();
const createdAt = () => timestamp("created_at", { withTimezone: true }).notNull().defaultNow();
const updatedAt = () => timestamp("updated_at", { withTimezone: true }).notNull().defaultNow().$onUpdate(() => new Date());

export const organizations = pgTable("organizations", {
  id: id(),
  name: varchar("name", { length: 200 }).notNull(),
  createdAt: createdAt(),
  updatedAt: updatedAt(),
});

export const users = pgTable("users", {
  id: id(),
  organizationId: uuid("organization_id").notNull().references(() => organizations.id, { onDelete: "cascade" }),
  email: varchar("email", { length: 320 }).notNull().unique(),
  passwordHash: varchar("password_hash", { length: 255 }).notNull(),
  fullName: varchar("full_name", { length: 200 }).notNull(),
  role: roleEnum("role").notNull().default("engineer"),
  isActive: boolean("is_active").notNull().default(true),
  createdAt: createdAt(),
  updatedAt: updatedAt(),
}, (t) => [index("users_organization_id_idx").on(t.organizationId)]);

export const projects = pgTable("projects", {
  id: id(),
  organizationId: uuid("organization_id").notNull().references(() => organizations.id, { onDelete: "cascade" }),
  name: varchar("name", { length: 200 }).notNull(),
  code: varchar("code", { length: 80 }).notNull(),
  description: text("description"),
  location: varchar("location", { length: 300 }),
  startDate: date("start_date"),
  endDate: date("end_date"),
  createdAt: createdAt(),
  updatedAt: updatedAt(),
}, (t) => [unique("uq_projects_org_code").on(t.organizationId, t.code), index("projects_organization_id_idx").on(t.organizationId)]);

export const boqItems = pgTable("boq_items", {
  id: id(),
  projectId: uuid("project_id").notNull().references(() => projects.id, { onDelete: "cascade" }),
  itemCode: varchar("item_code", { length: 80 }).notNull(),
  description: varchar("description", { length: 500 }).notNull(),
  unit: varchar("unit", { length: 30 }).notNull(),
  plannedQuantity: numeric("planned_quantity", { precision: 18, scale: 4 }).notNull(),
  unitRate: numeric("unit_rate", { precision: 18, scale: 2 }).notNull().default("0"),
  createdAt: createdAt(),
  updatedAt: updatedAt(),
}, (t) => [unique("uq_boq_project_item_code").on(t.projectId, t.itemCode), index("boq_items_project_id_idx").on(t.projectId)]);

export const dailySiteRecords = pgTable("daily_site_records", {
  id: id(),
  projectId: uuid("project_id").notNull().references(() => projects.id, { onDelete: "cascade" }),
  recordDate: date("record_date").notNull(),
  weather: varchar("weather", { length: 120 }),
  workforceCount: integer("workforce_count").notNull().default(0),
  workPerformed: text("work_performed").notNull(),
  issues: text("issues"),
  createdById: uuid("created_by_id").notNull().references(() => users.id),
  createdAt: createdAt(),
  updatedAt: updatedAt(),
}, (t) => [index("daily_site_records_project_id_idx").on(t.projectId), index("daily_site_records_record_date_idx").on(t.recordDate)]);

export const measurements = pgTable("measurements", {
  id: id(),
  projectId: uuid("project_id").notNull().references(() => projects.id, { onDelete: "cascade" }),
  boqItemId: uuid("boq_item_id").notNull().references(() => boqItems.id),
  createdById: uuid("created_by_id").notNull().references(() => users.id),
  status: measurementStatusEnum("status").notNull().default("draft"),
  measuredOn: date("measured_on").notNull(),
  location: varchar("location", { length: 300 }),
  dimensions: jsonb("dimensions").$type<Record<string, string>>().notNull(),
  quantity: numeric("quantity", { precision: 18, scale: 4 }).notNull(),
  description: text("description"),
  submittedAt: timestamp("submitted_at", { withTimezone: true }),
  reviewedAt: timestamp("reviewed_at", { withTimezone: true }),
  reviewedById: uuid("reviewed_by_id").references(() => users.id),
  createdAt: createdAt(),
  updatedAt: updatedAt(),
}, (t) => [index("measurements_project_id_idx").on(t.projectId), index("measurements_boq_item_id_idx").on(t.boqItemId), index("measurements_status_idx").on(t.status)]);

export const attachments = pgTable("attachments", {
  id: id(),
  projectId: uuid("project_id").notNull().references(() => projects.id, { onDelete: "cascade" }),
  uploadedById: uuid("uploaded_by_id").notNull().references(() => users.id),
  originalFilename: varchar("original_filename", { length: 255 }).notNull(),
  storageKey: varchar("storage_key", { length: 80 }).notNull().unique(),
  contentType: varchar("content_type", { length: 150 }).notNull(),
  sizeBytes: integer("size_bytes").notNull(),
  sha256: varchar("sha256", { length: 64 }).notNull(),
  measurementId: uuid("measurement_id").references(() => measurements.id, { onDelete: "set null" }),
  createdAt: createdAt(),
  updatedAt: updatedAt(),
}, (t) => [index("attachments_project_id_idx").on(t.projectId)]);

export const reviewComments = pgTable("review_comments", {
  id: id(),
  measurementId: uuid("measurement_id").notNull().references(() => measurements.id, { onDelete: "cascade" }),
  authorId: uuid("author_id").notNull().references(() => users.id),
  body: text("body").notNull(),
  createdAt: createdAt(),
  updatedAt: updatedAt(),
}, (t) => [index("review_comments_measurement_id_idx").on(t.measurementId)]);

export const auditEvents = pgTable("audit_events", {
  id: id(),
  organizationId: uuid("organization_id").notNull().references(() => organizations.id, { onDelete: "cascade" }),
  projectId: uuid("project_id").notNull().references(() => projects.id, { onDelete: "cascade" }),
  measurementId: uuid("measurement_id").notNull().references(() => measurements.id, { onDelete: "cascade" }),
  actorId: uuid("actor_id").notNull().references(() => users.id),
  action: varchar("action", { length: 80 }).notNull(),
  fromStatus: varchar("from_status", { length: 40 }),
  toStatus: varchar("to_status", { length: 40 }),
  detail: text("detail"),
  occurredAt: timestamp("occurred_at", { withTimezone: true }).notNull().defaultNow(),
}, (t) => [index("audit_events_measurement_id_idx").on(t.measurementId), index("audit_events_project_id_idx").on(t.projectId)]);

export const draftBills = pgTable("draft_bills", {
  id: id(),
  projectId: uuid("project_id").notNull().references(() => projects.id, { onDelete: "cascade" }),
  billNumber: varchar("bill_number", { length: 80 }).notNull(),
  periodStart: date("period_start").notNull(),
  periodEnd: date("period_end").notNull(),
  status: varchar("status", { length: 30 }).notNull().default("draft"),
  createdById: uuid("created_by_id").notNull().references(() => users.id),
  createdAt: createdAt(),
  updatedAt: updatedAt(),
}, (t) => [unique("uq_bill_project_number").on(t.projectId, t.billNumber), index("draft_bills_project_id_idx").on(t.projectId)]);

export const draftBillLines = pgTable("draft_bill_lines", {
  id: id(),
  billId: uuid("bill_id").notNull().references(() => draftBills.id, { onDelete: "cascade" }),
  boqItemId: uuid("boq_item_id").notNull().references(() => boqItems.id),
  quantity: numeric("quantity", { precision: 18, scale: 4 }).notNull(),
  unitRate: numeric("unit_rate", { precision: 18, scale: 2 }).notNull(),
  amount: numeric("amount", { precision: 18, scale: 2 }).notNull(),
}, (t) => [index("draft_bill_lines_bill_id_idx").on(t.billId)]);
