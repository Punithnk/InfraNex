CREATE TYPE "measurement_status" AS ENUM('draft', 'submitted', 'approved', 'correction_requested');--> statement-breakpoint
CREATE TYPE "role" AS ENUM('admin', 'manager', 'engineer', 'reviewer', 'viewer');--> statement-breakpoint
CREATE TABLE "attachments" (
	"id" uuid PRIMARY KEY DEFAULT gen_random_uuid(),
	"project_id" uuid NOT NULL,
	"uploaded_by_id" uuid NOT NULL,
	"original_filename" varchar(255) NOT NULL,
	"storage_key" varchar(80) NOT NULL UNIQUE,
	"content_type" varchar(150) NOT NULL,
	"size_bytes" integer NOT NULL,
	"sha256" varchar(64) NOT NULL,
	"measurement_id" uuid,
	"created_at" timestamp with time zone DEFAULT now() NOT NULL,
	"updated_at" timestamp with time zone DEFAULT now() NOT NULL
);
--> statement-breakpoint
CREATE TABLE "audit_events" (
	"id" uuid PRIMARY KEY DEFAULT gen_random_uuid(),
	"organization_id" uuid NOT NULL,
	"project_id" uuid NOT NULL,
	"measurement_id" uuid NOT NULL,
	"actor_id" uuid NOT NULL,
	"action" varchar(80) NOT NULL,
	"from_status" varchar(40),
	"to_status" varchar(40),
	"detail" text,
	"occurred_at" timestamp with time zone DEFAULT now() NOT NULL
);
--> statement-breakpoint
CREATE TABLE "boq_items" (
	"id" uuid PRIMARY KEY DEFAULT gen_random_uuid(),
	"project_id" uuid NOT NULL,
	"item_code" varchar(80) NOT NULL,
	"description" varchar(500) NOT NULL,
	"unit" varchar(30) NOT NULL,
	"planned_quantity" numeric(18,4) NOT NULL,
	"unit_rate" numeric(18,2) DEFAULT '0' NOT NULL,
	"created_at" timestamp with time zone DEFAULT now() NOT NULL,
	"updated_at" timestamp with time zone DEFAULT now() NOT NULL,
	CONSTRAINT "uq_boq_project_item_code" UNIQUE("project_id","item_code")
);
--> statement-breakpoint
CREATE TABLE "daily_site_records" (
	"id" uuid PRIMARY KEY DEFAULT gen_random_uuid(),
	"project_id" uuid NOT NULL,
	"record_date" date NOT NULL,
	"weather" varchar(120),
	"workforce_count" integer DEFAULT 0 NOT NULL,
	"work_performed" text NOT NULL,
	"issues" text,
	"created_by_id" uuid NOT NULL,
	"created_at" timestamp with time zone DEFAULT now() NOT NULL,
	"updated_at" timestamp with time zone DEFAULT now() NOT NULL
);
--> statement-breakpoint
CREATE TABLE "draft_bill_lines" (
	"id" uuid PRIMARY KEY DEFAULT gen_random_uuid(),
	"bill_id" uuid NOT NULL,
	"boq_item_id" uuid NOT NULL,
	"quantity" numeric(18,4) NOT NULL,
	"unit_rate" numeric(18,2) NOT NULL,
	"amount" numeric(18,2) NOT NULL
);
--> statement-breakpoint
CREATE TABLE "draft_bills" (
	"id" uuid PRIMARY KEY DEFAULT gen_random_uuid(),
	"project_id" uuid NOT NULL,
	"bill_number" varchar(80) NOT NULL,
	"period_start" date NOT NULL,
	"period_end" date NOT NULL,
	"status" varchar(30) DEFAULT 'draft' NOT NULL,
	"created_by_id" uuid NOT NULL,
	"created_at" timestamp with time zone DEFAULT now() NOT NULL,
	"updated_at" timestamp with time zone DEFAULT now() NOT NULL,
	CONSTRAINT "uq_bill_project_number" UNIQUE("project_id","bill_number")
);
--> statement-breakpoint
CREATE TABLE "measurements" (
	"id" uuid PRIMARY KEY DEFAULT gen_random_uuid(),
	"project_id" uuid NOT NULL,
	"boq_item_id" uuid NOT NULL,
	"created_by_id" uuid NOT NULL,
	"status" "measurement_status" DEFAULT 'draft'::"measurement_status" NOT NULL,
	"measured_on" date NOT NULL,
	"location" varchar(300),
	"dimensions" jsonb NOT NULL,
	"quantity" numeric(18,4) NOT NULL,
	"description" text,
	"submitted_at" timestamp with time zone,
	"reviewed_at" timestamp with time zone,
	"reviewed_by_id" uuid,
	"created_at" timestamp with time zone DEFAULT now() NOT NULL,
	"updated_at" timestamp with time zone DEFAULT now() NOT NULL
);
--> statement-breakpoint
CREATE TABLE "organizations" (
	"id" uuid PRIMARY KEY DEFAULT gen_random_uuid(),
	"name" varchar(200) NOT NULL,
	"created_at" timestamp with time zone DEFAULT now() NOT NULL,
	"updated_at" timestamp with time zone DEFAULT now() NOT NULL
);
--> statement-breakpoint
CREATE TABLE "projects" (
	"id" uuid PRIMARY KEY DEFAULT gen_random_uuid(),
	"organization_id" uuid NOT NULL,
	"name" varchar(200) NOT NULL,
	"code" varchar(80) NOT NULL,
	"description" text,
	"location" varchar(300),
	"start_date" date,
	"end_date" date,
	"created_at" timestamp with time zone DEFAULT now() NOT NULL,
	"updated_at" timestamp with time zone DEFAULT now() NOT NULL,
	CONSTRAINT "uq_projects_org_code" UNIQUE("organization_id","code")
);
--> statement-breakpoint
CREATE TABLE "review_comments" (
	"id" uuid PRIMARY KEY DEFAULT gen_random_uuid(),
	"measurement_id" uuid NOT NULL,
	"author_id" uuid NOT NULL,
	"body" text NOT NULL,
	"created_at" timestamp with time zone DEFAULT now() NOT NULL,
	"updated_at" timestamp with time zone DEFAULT now() NOT NULL
);
--> statement-breakpoint
CREATE TABLE "users" (
	"id" uuid PRIMARY KEY DEFAULT gen_random_uuid(),
	"organization_id" uuid NOT NULL,
	"email" varchar(320) NOT NULL UNIQUE,
	"password_hash" varchar(255) NOT NULL,
	"full_name" varchar(200) NOT NULL,
	"role" "role" DEFAULT 'engineer'::"role" NOT NULL,
	"is_active" boolean DEFAULT true NOT NULL,
	"created_at" timestamp with time zone DEFAULT now() NOT NULL,
	"updated_at" timestamp with time zone DEFAULT now() NOT NULL
);
--> statement-breakpoint
CREATE INDEX "attachments_project_id_idx" ON "attachments" ("project_id");--> statement-breakpoint
CREATE INDEX "audit_events_measurement_id_idx" ON "audit_events" ("measurement_id");--> statement-breakpoint
CREATE INDEX "audit_events_project_id_idx" ON "audit_events" ("project_id");--> statement-breakpoint
CREATE INDEX "boq_items_project_id_idx" ON "boq_items" ("project_id");--> statement-breakpoint
CREATE INDEX "daily_site_records_project_id_idx" ON "daily_site_records" ("project_id");--> statement-breakpoint
CREATE INDEX "daily_site_records_record_date_idx" ON "daily_site_records" ("record_date");--> statement-breakpoint
CREATE INDEX "draft_bill_lines_bill_id_idx" ON "draft_bill_lines" ("bill_id");--> statement-breakpoint
CREATE INDEX "draft_bills_project_id_idx" ON "draft_bills" ("project_id");--> statement-breakpoint
CREATE INDEX "measurements_project_id_idx" ON "measurements" ("project_id");--> statement-breakpoint
CREATE INDEX "measurements_boq_item_id_idx" ON "measurements" ("boq_item_id");--> statement-breakpoint
CREATE INDEX "measurements_status_idx" ON "measurements" ("status");--> statement-breakpoint
CREATE INDEX "projects_organization_id_idx" ON "projects" ("organization_id");--> statement-breakpoint
CREATE INDEX "review_comments_measurement_id_idx" ON "review_comments" ("measurement_id");--> statement-breakpoint
CREATE INDEX "users_organization_id_idx" ON "users" ("organization_id");--> statement-breakpoint
ALTER TABLE "attachments" ADD CONSTRAINT "attachments_project_id_projects_id_fkey" FOREIGN KEY ("project_id") REFERENCES "projects"("id") ON DELETE CASCADE;--> statement-breakpoint
ALTER TABLE "attachments" ADD CONSTRAINT "attachments_uploaded_by_id_users_id_fkey" FOREIGN KEY ("uploaded_by_id") REFERENCES "users"("id");--> statement-breakpoint
ALTER TABLE "attachments" ADD CONSTRAINT "attachments_measurement_id_measurements_id_fkey" FOREIGN KEY ("measurement_id") REFERENCES "measurements"("id") ON DELETE SET NULL;--> statement-breakpoint
ALTER TABLE "audit_events" ADD CONSTRAINT "audit_events_organization_id_organizations_id_fkey" FOREIGN KEY ("organization_id") REFERENCES "organizations"("id") ON DELETE CASCADE;--> statement-breakpoint
ALTER TABLE "audit_events" ADD CONSTRAINT "audit_events_project_id_projects_id_fkey" FOREIGN KEY ("project_id") REFERENCES "projects"("id") ON DELETE CASCADE;--> statement-breakpoint
ALTER TABLE "audit_events" ADD CONSTRAINT "audit_events_measurement_id_measurements_id_fkey" FOREIGN KEY ("measurement_id") REFERENCES "measurements"("id") ON DELETE CASCADE;--> statement-breakpoint
ALTER TABLE "audit_events" ADD CONSTRAINT "audit_events_actor_id_users_id_fkey" FOREIGN KEY ("actor_id") REFERENCES "users"("id");--> statement-breakpoint
ALTER TABLE "boq_items" ADD CONSTRAINT "boq_items_project_id_projects_id_fkey" FOREIGN KEY ("project_id") REFERENCES "projects"("id") ON DELETE CASCADE;--> statement-breakpoint
ALTER TABLE "daily_site_records" ADD CONSTRAINT "daily_site_records_project_id_projects_id_fkey" FOREIGN KEY ("project_id") REFERENCES "projects"("id") ON DELETE CASCADE;--> statement-breakpoint
ALTER TABLE "daily_site_records" ADD CONSTRAINT "daily_site_records_created_by_id_users_id_fkey" FOREIGN KEY ("created_by_id") REFERENCES "users"("id");--> statement-breakpoint
ALTER TABLE "draft_bill_lines" ADD CONSTRAINT "draft_bill_lines_bill_id_draft_bills_id_fkey" FOREIGN KEY ("bill_id") REFERENCES "draft_bills"("id") ON DELETE CASCADE;--> statement-breakpoint
ALTER TABLE "draft_bill_lines" ADD CONSTRAINT "draft_bill_lines_boq_item_id_boq_items_id_fkey" FOREIGN KEY ("boq_item_id") REFERENCES "boq_items"("id");--> statement-breakpoint
ALTER TABLE "draft_bills" ADD CONSTRAINT "draft_bills_project_id_projects_id_fkey" FOREIGN KEY ("project_id") REFERENCES "projects"("id") ON DELETE CASCADE;--> statement-breakpoint
ALTER TABLE "draft_bills" ADD CONSTRAINT "draft_bills_created_by_id_users_id_fkey" FOREIGN KEY ("created_by_id") REFERENCES "users"("id");--> statement-breakpoint
ALTER TABLE "measurements" ADD CONSTRAINT "measurements_project_id_projects_id_fkey" FOREIGN KEY ("project_id") REFERENCES "projects"("id") ON DELETE CASCADE;--> statement-breakpoint
ALTER TABLE "measurements" ADD CONSTRAINT "measurements_boq_item_id_boq_items_id_fkey" FOREIGN KEY ("boq_item_id") REFERENCES "boq_items"("id");--> statement-breakpoint
ALTER TABLE "measurements" ADD CONSTRAINT "measurements_created_by_id_users_id_fkey" FOREIGN KEY ("created_by_id") REFERENCES "users"("id");--> statement-breakpoint
ALTER TABLE "measurements" ADD CONSTRAINT "measurements_reviewed_by_id_users_id_fkey" FOREIGN KEY ("reviewed_by_id") REFERENCES "users"("id");--> statement-breakpoint
ALTER TABLE "projects" ADD CONSTRAINT "projects_organization_id_organizations_id_fkey" FOREIGN KEY ("organization_id") REFERENCES "organizations"("id") ON DELETE CASCADE;--> statement-breakpoint
ALTER TABLE "review_comments" ADD CONSTRAINT "review_comments_measurement_id_measurements_id_fkey" FOREIGN KEY ("measurement_id") REFERENCES "measurements"("id") ON DELETE CASCADE;--> statement-breakpoint
ALTER TABLE "review_comments" ADD CONSTRAINT "review_comments_author_id_users_id_fkey" FOREIGN KEY ("author_id") REFERENCES "users"("id");--> statement-breakpoint
ALTER TABLE "users" ADD CONSTRAINT "users_organization_id_organizations_id_fkey" FOREIGN KEY ("organization_id") REFERENCES "organizations"("id") ON DELETE CASCADE;