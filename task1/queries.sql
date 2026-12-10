SELECT
    t.id                                   AS transfer_id,
    c.full_name                            AS customer_name,
    r.full_name                            AS recipient_name,
    t.amount,
    t.fee,
    t.total,
    t.created_at,
    date_trunc('minute', now() - t.created_at) AS pending_for
FROM transfers  t
JOIN customers  c ON c.id = t.customer_id
JOIN recipients r ON r.id = t.recipient_id
WHERE t.status = 'PENDING'
  AND t.created_at < now() - interval '1 hour'
ORDER BY t.created_at ASC;

-- 
WITH this_month AS (
    SELECT
        date_trunc('month', now() AT TIME ZONE 'Africa/Harare') AT TIME ZONE 'Africa/Harare'                       AS starts_at,
        (date_trunc('month', now() AT TIME ZONE 'Africa/Harare') + interval '1 month') AT TIME ZONE 'Africa/Harare' AS ends_at
)
SELECT
    c.id               AS customer_id,
    c.full_name        AS customer_name,
    COUNT(*)           AS transfer_count,
    SUM(t.amount)      AS total_amount,
    SUM(t.fee)         AS total_fees,
    SUM(t.total)       AS total_charged
FROM transfers t
JOIN customers c ON c.id = t.customer_id
CROSS JOIN this_month m
WHERE t.created_at >= m.starts_at
  AND t.created_at <  m.ends_at
  AND t.status IN ('PAID', 'PENDING')
GROUP BY c.id, c.full_name
ORDER BY total_amount DESC, c.full_name ASC;

-- Customers with no transfers 
SELECT
    c.id,
    c.full_name,
    c.email,
    c.created_at
FROM customers c
WHERE NOT EXISTS (
    SELECT 1
    FROM transfers t
    WHERE t.customer_id = c.id
)
ORDER BY c.full_name;
