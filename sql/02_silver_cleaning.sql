USE medaxis_silver;

-- 1. Clean Sales (Deduplicate 25 rows + Standardise Order_Date)
DROP TABLE IF EXISTS clean_sales;
CREATE TABLE clean_sales AS
WITH ranked_sales AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY Order_Reference ORDER BY Order_Date) AS rn
    FROM medaxis_bronze.raw_sales
)
SELECT
    Order_Reference,
    CASE
        WHEN Order_Date LIKE '%/%' THEN STR_TO_DATE(Order_Date, '%d/%m/%Y')
        ELSE STR_TO_DATE(Order_Date, '%Y-%m-%d')
    END AS Order_Date,
    Quote_Status,
    Channel,
    Customer_ID,
    TRIM(Customer_Name) AS Customer_Name,
    Segment,
    City_Emirate,
    Country,
    SKU_ID,
    Product_Name,
    Division,
    Brand,
    CAST(Qty AS UNSIGNED) AS Qty,
    CAST(Unit_Landed_Cost_AED AS DECIMAL(12,2)) AS Unit_Landed_Cost_AED,
    CAST(Net_Sales_AED AS DECIMAL(14,2)) AS Net_Sales_AED,
    VAT_Class,
    CAST(VAT_Amount_AED AS DECIMAL(14,2)) AS VAT_Amount_AED,
    CAST(Gross_Invoice_AED AS DECIMAL(14,2)) AS Gross_Invoice_AED,
    STR_TO_DATE(Due_Date, '%Y-%m-%d') AS Due_Date,
    Payment_Status,
    OTIF_Met
FROM ranked_sales
WHERE rn = 1;

-- 2. Clean Inventory Batches (Flag missing Batch_Lot_ID + Compute FEFO Expiry Buckets)
DROP TABLE IF EXISTS clean_inventory;
CREATE TABLE clean_inventory AS
SELECT
    COALESCE(NULLIF(TRIM(Batch_Lot_ID), ''), 'UNASSIGNED-AUDIT') AS Batch_Lot_ID,
    Warehouse,
    SKU_ID,
    Product_Name,
    Division,
    Is_Consumable,
    STR_TO_DATE(Received_Date, '%Y-%m-%d') AS Received_Date,
    STR_TO_DATE(Expiry_Date, '%Y-%m-%d') AS Expiry_Date,
    DATEDIFF(STR_TO_DATE(Expiry_Date, '%Y-%m-%d'), '2026-11-30') AS Days_to_Expiry,
    CASE
        WHEN Is_Consumable = 'No' THEN 'Non-Consumable'
        WHEN DATEDIFF(STR_TO_DATE(Expiry_Date, '%Y-%m-%d'), '2026-11-30') < 0 THEN 'Expired'
        WHEN DATEDIFF(STR_TO_DATE(Expiry_Date, '%Y-%m-%d'), '2026-11-30') <= 30 THEN '0-30 Days'
        WHEN DATEDIFF(STR_TO_DATE(Expiry_Date, '%Y-%m-%d'), '2026-11-30') <= 60 THEN '31-60 Days'
        WHEN DATEDIFF(STR_TO_DATE(Expiry_Date, '%Y-%m-%d'), '2026-11-30') <= 90 THEN '61-90 Days'
        WHEN DATEDIFF(STR_TO_DATE(Expiry_Date, '%Y-%m-%d'), '2026-11-30') <= 180 THEN '91-180 Days'
        ELSE '>180 Days'
    END AS Expiry_Bucket,
    Closing_Stock,
    Reorder_Point,
    Unit_Landed_Cost_AED,
    Stock_Value_AED
FROM medaxis_bronze.raw_inventory;

-- 3. Data Quality Audit Log
DROP TABLE IF EXISTS silver_data_quality_audit;
CREATE TABLE silver_data_quality_audit AS
SELECT
    'Sales_Orders_Invoices' AS Table_Name,
    (SELECT COUNT(*) FROM medaxis_bronze.raw_sales) AS Raw_Rows,
    (SELECT COUNT(*) FROM medaxis_silver.clean_sales) AS Clean_Rows,
    (SELECT COUNT(*) FROM medaxis_bronze.raw_sales) - (SELECT COUNT(*) FROM medaxis_silver.clean_sales) AS Issues_Fixed,
    'Removed duplicate Order_Reference rows & standardised mixed dates' AS Audit_Note
UNION ALL
SELECT
    'Inventory_Batches_FEFO',
    (SELECT COUNT(*) FROM medaxis_bronze.raw_inventory),
    (SELECT COUNT(*) FROM medaxis_silver.clean_inventory),
    (SELECT COUNT(*) FROM medaxis_silver.clean_inventory WHERE Batch_Lot_ID = 'UNASSIGNED-AUDIT'),
    'Flagged missing Batch_Lot_IDs as UNASSIGNED-AUDIT & added FEFO buckets';

SELECT * FROM silver_data_quality_audit;