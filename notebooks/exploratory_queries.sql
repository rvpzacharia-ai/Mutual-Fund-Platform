SELECT COUNT(*) FROM companies;

SELECT COUNT(*) FROM profitandloss;

SELECT AVG(sales) FROM profitandloss;

SELECT MAX(net_profit) FROM profitandloss;

SELECT company_name
FROM companies
ORDER BY company_name;

SELECT company_id, COUNT(*)
FROM profitandloss
GROUP BY company_id;

SELECT broad_sector, COUNT(*)
FROM sectors
GROUP BY broad_sector;

SELECT *
FROM financial_ratios
LIMIT 10;

SELECT *
FROM stock_prices
ORDER BY date DESC
LIMIT 20;

PRAGMA foreign_key_check;