# InfraNex Database Schema

Core tables:

- organizations: tenant boundary.
- users: organization membership, role and password hash.
- projects: organization projects.
- boq_items: contractual project quantities and rates.
- daily_site_records: dated execution records.
- attachments: private file metadata.
- measurements: dimensions, calculated quantity and status.
- review_comments: reviewer notes and correction explanations.
- audit_events: measurement lifecycle history.
- draft_bills: billing period headers.
- draft_bill_lines: bill quantities, rates and amounts.

UUID primary keys are used. Organization and project foreign keys enforce tenant ownership. Numeric columns store quantity and money values with fixed precision.
