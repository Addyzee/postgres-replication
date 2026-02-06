-- Create 20 tenants
INSERT INTO tenants (name, plan)
SELECT
  'Tenant ' || gs::text,
  CASE WHEN gs % 3 = 0 THEN 'pro' ELSE 'basic' END
FROM generate_series(1, 20) gs
ON CONFLICT DO NOTHING;

-- Create ~10,000 transactions spread across tenants
INSERT INTO transactions (tenant_id, amount, type, status, created_at)
SELECT
  t.tenant_id,
  round((random() * 5000)::numeric, 2) AS amount,
  CASE WHEN random() < 0.1 THEN 'refund' ELSE 'sale' END AS type,
  CASE
    WHEN random() < 0.85 THEN 'completed'
    WHEN random() < 0.95 THEN 'pending'
    ELSE 'failed'
  END AS status,
  now() - (random() * interval '14 days') AS created_at
FROM tenants t
CROSS JOIN generate_series(1, 500) gs;