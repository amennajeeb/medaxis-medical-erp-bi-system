USE medaxis_gold;

CREATE OR REPLACE VIEW dim_products AS
SELECT
    Internal_Reference AS SKU_ID,
    Name AS Product_Name,
    Product_Category AS Division,
    Brand,
    Origin_Country,
    Supplier_Currency,
    Sales_Price AS List_Price_AED,
    Cost AS Unit_Landed_Cost_AED,
    Tracking,
    Is_Consumable,
    VAT_Class,
    Reorder_Point
FROM medaxis_bronze.raw_products;

CREATE OR REPLACE VIEW dim_customers AS
SELECT
    Customer_ID,
    Name AS Customer_Name,
    Segment,
    City,
    Country,
    Credit_Terms_Days,
    Tax_ID_TRN
FROM medaxis_bronze.raw_customers;

CREATE OR REPLACE VIEW fact_sales AS
SELECT
    Order_Reference,
    Order_Date,
    Quote_Status,
    Channel,
    Customer_ID,
    SKU_ID,
    Qty,
    Unit_Landed_Cost_AED,
    ROUND(Qty * Unit_Landed_Cost_AED, 2) AS Landed_COGS_AED,
    Net_Sales_AED,
    ROUND(Net_Sales_AED - (Qty * Unit_Landed_Cost_AED), 2) AS Gross_Profit_AED,
    VAT_Class,
    VAT_Amount_AED,
    Gross_Invoice_AED,
    Due_Date,
    Payment_Status,
    OTIF_Met
FROM medaxis_silver.clean_sales;

CREATE OR REPLACE VIEW fact_inventory_fefo AS
SELECT * FROM medaxis_silver.clean_inventory;

CREATE OR REPLACE VIEW fact_purchase_imports AS
SELECT
    PO_Number,
    STR_TO_DATE(PO_Date, '%Y-%m-%d') AS PO_Date,
    Supplier_Brand,
    Origin_Country,
    SKU_ID,
    PO_Qty,
    FOB_Value_AED,
    Freight_Cost_AED,
    Customs_Clearing_AED,
    Total_Landed_Cost_AED,
    Contracted_Lead_Time_Days,
    Actual_Lead_Time_Days,
    (Actual_Lead_Time_Days - Contracted_Lead_Time_Days) AS Lead_Time_Variance_Days,
    Supplier_On_Time
FROM medaxis_bronze.raw_purchases;

CREATE OR REPLACE VIEW fact_service_sla AS
SELECT
    Ticket_ID,
    Service_Hub,
    STR_TO_DATE(Opened_Date, '%Y-%m-%d') AS Opened_Date,
    Customer_ID,
    SKU_ID,
    Ticket_Type,
    Assigned_Engineer,
    SLA_Target_Hours,
    Actual_Resolution_Hours,
    SLA_Met
FROM medaxis_bronze.raw_service_sla;

-- Benchmark Check
SELECT
    ROUND(SUM(Net_Sales_AED), 2) AS Total_Won_Revenue_AED,
    ROUND(SUM(Gross_Profit_AED) / SUM(Net_Sales_AED) * 100, 1) AS Gross_Margin_Pct
FROM fact_sales
WHERE Quote_Status = 'Won';