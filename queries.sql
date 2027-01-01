SELECT 'customers' AS tbl, COUNT(*) AS rows_cnt FROM customers
UNION ALL
SELECT 'transactions', COUNT(*) FROM transactions;

SELECT *
FROM customers
LIMIT 5;


SELECT *
FROM transactions  
LIMIT 5;

SELECT 
    c.customer_id,
    c.full_name,
    c.risk_level,
    MIN(t.tx_date) AS first_tx_date,
    MAX(t.tx_date) AS last_tx_date,
    ROUND(SUM(t.amount_eur), 2) AS total_tx_amount,
    t.direction,
    COUNT(*) AS tx_count
FROM customers c
JOIN transactions t 
    ON c.customer_id = t.customer_id
WHERE 
    t.tx_type = 'CASH'
    AND t.amount_eur BETWEEN 9000 AND 9999.99
GROUP BY
    c.customer_id, 
    c.full_name, 
    c.risk_level,
    t.direction
HAVING 
    COUNT(*) >= 2
ORDER BY
    total_tx_amount DESC;

SELECT 
    c.customer_id,
    c.full_name,
    c.risk_level,
    t_in.tx_date AS in_date,
    t_in.amount_eur AS in_amount,
    t_in.counterparty_country AS origin_country,
    t_out.tx_date AS out_date,
    t_out.amount_eur AS out_amount,
    t_out.counterparty_country AS dest_country,
    t_out.tx_date - t_in.tx_date AS days_between,
    ROUND(t_out.amount_eur / t_in.amount_eur, 2) AS ratio
FROM customers c
JOIN transactions t_in
    ON c.customer_id = t_in.customer_id
JOIN transactions t_out
    ON c.customer_id = t_out.customer_id
WHERE 
    t_in.direction = 'IN'
    AND t_out.direction = 'OUT'
    AND t_in.tx_type = 'SWIFT'
    AND t_out.tx_type = 'SWIFT'
    AND t_in.amount_eur > 10000
    AND t_out.amount_eur > 10000
    AND t_out.tx_date > t_in.tx_date
    AND t_out.tx_date - t_in.tx_date <= 30
    AND ROUND(t_out.amount_eur / t_in.amount_eur, 2) BETWEEN 0.9 AND 1.1
ORDER BY
    t_in.tx_date,
    risk_level DESC;