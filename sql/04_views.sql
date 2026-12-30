USE OceanLinkDB;


-- 1. One row per shipment, with everything joined in
CREATE OR ALTER VIEW dbo.vw_Shipment_Fact AS
SELECT
    s.Shipment_ID,
    s.Shipment_Date,
    YEAR(s.Shipment_Date)                                           AS Shipment_Year,
    DATEFROMPARTS(YEAR(s.Shipment_Date), MONTH(s.Shipment_Date), 1) AS Shipment_Month,
    s.Shipment_Status,
    s.Expected_Delivery_Date,
    s.Actual_Delivery_Date,
    s.Transit_Days,
    s.Delay_Days,
    s.On_Time,
    s.Route,
    s.Shipment_Weight,
    cu.Customer_Name,  cu.Customer_Type,  cu.Country AS Customer_Country,
    ca.Carrier_Name,   ca.Carrier_Type,
    po.Port_Name AS Origin_Port,       po.Country AS Origin_Country,
    pde.Port_Name AS Destination_Port, pde.Country AS Destination_Country,
    cn.Container_Type,
    v.Vessel_Name,     v.Vessel_Status,
    ct.Transportation_Cost, ct.Warehouse_Cost, ct.Customs_Cost,
    ct.Total_Logistics_Cost, ct.Customs_Cost_Missing,
    cl.Clearance_Status, cl.Clearance_Date, cl.Customs_Fee,
    DATEDIFF(DAY, s.Shipment_Date, cl.Clearance_Date)               AS Clearance_Days,
    s.Shipment_Date_Invalid, s.Status_Imputed, s.Status_Date_Conflict, s.Weight_Missing
FROM dbo.Shipment_Details s
JOIN dbo.Customer_Master   cu  ON cu.Customer_ID  = s.Customer_ID
JOIN dbo.Carrier_Master    ca  ON ca.Carrier_ID   = s.Carrier_ID
JOIN dbo.Port_Master       po  ON po.Port_ID      = s.Origin_Port_ID
JOIN dbo.Port_Master       pde ON pde.Port_ID     = s.Destination_Port_ID
JOIN dbo.Container_Master  cn  ON cn.Container_ID = s.Container_ID
JOIN dbo.Vessel_Schedule   v   ON v.Voyage_ID     = s.Voyage_ID
JOIN dbo.Cost_Analysis     ct  ON ct.Shipment_ID  = s.Shipment_ID
JOIN dbo.Customs_Clearance cl  ON cl.Shipment_ID  = s.Shipment_ID;


-- 2. One row per carrier
CREATE OR ALTER VIEW dbo.vw_Carrier_Performance AS
SELECT
    ca.Carrier_ID, ca.Carrier_Name, ca.Carrier_Type, ca.Service_Status,
    COUNT(*) AS Shipments,
    SUM(CASE WHEN s.On_Time IS NOT NULL THEN 1 ELSE 0 END) AS Completed_Deliveries,
    CAST(100.0 * SUM(CASE WHEN s.On_Time = 'On Time' THEN 1 ELSE 0 END)
         / NULLIF(SUM(CASE WHEN s.On_Time IS NOT NULL THEN 1 ELSE 0 END), 0) AS DECIMAL(5,1)) AS On_Time_Pct,
    CAST(100.0 * SUM(CASE WHEN s.Shipment_Status = 'Delayed' THEN 1 ELSE 0 END)
         / NULLIF(SUM(CASE WHEN s.On_Time IS NOT NULL THEN 1 ELSE 0 END), 0) AS DECIMAL(5,1)) AS Delayed_Status_Pct,
    CAST(AVG(CAST(s.Transit_Days AS FLOAT)) AS DECIMAL(5,1)) AS Avg_Transit_Days,
    CAST(AVG(CAST(s.Delay_Days   AS FLOAT)) AS DECIMAL(5,1)) AS Avg_Delay_Days,
    CAST(AVG(CASE WHEN ct.Customs_Cost_Missing = 0 THEN ct.Total_Logistics_Cost END) AS DECIMAL(12,0)) AS Avg_Cost_Per_Shipment
FROM dbo.Carrier_Master ca
JOIN dbo.Shipment_Details s ON s.Carrier_ID  = ca.Carrier_ID
JOIN dbo.Cost_Analysis   ct ON ct.Shipment_ID = s.Shipment_ID
GROUP BY ca.Carrier_ID, ca.Carrier_Name, ca.Carrier_Type, ca.Service_Status;

-- 3. One row per port
CREATE OR ALTER VIEW dbo.vw_Port_Performance AS
WITH dest AS (
    SELECT Destination_Port_ID AS Port_ID,
           COUNT(*) AS Shipments_In,
           SUM(CASE WHEN On_Time IS NOT NULL THEN 1 ELSE 0 END) AS Completed_Deliveries,
           CAST(100.0 * SUM(CASE WHEN On_Time = 'On Time' THEN 1 ELSE 0 END)
                / NULLIF(SUM(CASE WHEN On_Time IS NOT NULL THEN 1 ELSE 0 END), 0) AS DECIMAL(5,1)) AS On_Time_Pct,
           CAST(AVG(CAST(Delay_Days AS FLOAT)) AS DECIMAL(5,1)) AS Avg_Delay_Days,
           SUM(CASE WHEN Shipment_Status = 'Delayed' THEN 1 ELSE 0 END) AS Delayed_Status_Count
    FROM dbo.Shipment_Details
    GROUP BY Destination_Port_ID
),
orig AS (
    SELECT Origin_Port_ID AS Port_ID, COUNT(*) AS Shipments_Out
    FROM dbo.Shipment_Details
    GROUP BY Origin_Port_ID
)
SELECT p.Port_ID, p.Port_Name, p.Country, p.Port_Type, p.Port_Source,
       ISNULL(o.Shipments_Out, 0) AS Shipments_As_Origin,
       ISNULL(d.Shipments_In, 0)  AS Shipments_As_Destination,
       ISNULL(o.Shipments_Out, 0) + ISNULL(d.Shipments_In, 0) AS Total_Shipments,
       d.Completed_Deliveries, d.On_Time_Pct, d.Avg_Delay_Days,
       ISNULL(d.Delayed_Status_Count, 0) AS Delayed_Status_Count
FROM dbo.Port_Master p
LEFT JOIN orig o ON o.Port_ID = p.Port_ID
LEFT JOIN dest d ON d.Port_ID = p.Port_ID;


-- 4. One row per month
CREATE OR ALTER VIEW dbo.vw_Monthly_Trend AS
SELECT
    DATEFROMPARTS(YEAR(s.Shipment_Date), MONTH(s.Shipment_Date), 1) AS Shipment_Month,
    COUNT(*) AS Shipments,
    SUM(CASE WHEN s.On_Time IS NOT NULL THEN 1 ELSE 0 END) AS Completed_Deliveries,
    CAST(100.0 * SUM(CASE WHEN s.On_Time = 'On Time' THEN 1 ELSE 0 END)
         / NULLIF(SUM(CASE WHEN s.On_Time IS NOT NULL THEN 1 ELSE 0 END), 0) AS DECIMAL(5,1)) AS On_Time_Pct,
    SUM(CASE WHEN s.Shipment_Status = 'Delayed' THEN 1 ELSE 0 END) AS Delayed_Status_Count,
    CAST(AVG(CAST(s.Transit_Days AS FLOAT)) AS DECIMAL(5,1)) AS Avg_Transit_Days,
    CAST(AVG(CASE WHEN ct.Customs_Cost_Missing = 0 THEN ct.Total_Logistics_Cost END) AS DECIMAL(12,0)) AS Avg_Cost_Per_Shipment
FROM dbo.Shipment_Details s
JOIN dbo.Cost_Analysis ct ON ct.Shipment_ID = s.Shipment_ID
WHERE s.Shipment_Date IS NOT NULL
GROUP BY DATEFROMPARTS(YEAR(s.Shipment_Date), MONTH(s.Shipment_Date), 1);




SELECT 'vw_Shipment_Fact'       AS View_Name, COUNT(*) AS Row_Count FROM dbo.vw_Shipment_Fact
UNION ALL SELECT 'vw_Carrier_Performance', COUNT(*) FROM dbo.vw_Carrier_Performance
UNION ALL SELECT 'vw_Port_Performance',    COUNT(*) FROM dbo.vw_Port_Performance
UNION ALL SELECT 'vw_Monthly_Trend',       COUNT(*) FROM dbo.vw_Monthly_Trend;

SELECT TOP 3 Port_Name, Shipments_As_Destination FROM dbo.vw_Port_Performance ORDER BY Shipments_As_Destination DESC;
SELECT TOP 3 Shipment_Month, Shipments FROM dbo.vw_Monthly_Trend ORDER BY Shipment_Month;