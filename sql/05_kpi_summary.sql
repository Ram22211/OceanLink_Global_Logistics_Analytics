USE OceanLinkDB;

SELECT KPI, Value, Unit
FROM (
    SELECT 1 AS Ord, 'Total Shipments' AS KPI,
           CAST(COUNT(*) AS DECIMAL(18,1)) AS Value, 'count' AS Unit
    FROM dbo.Shipment_Details

    UNION ALL
    SELECT 2, 'On-Time Delivery %',
           CAST(100.0 * SUM(CASE WHEN On_Time = 'On Time' THEN 1 ELSE 0 END)
                / NULLIF(SUM(CASE WHEN On_Time IS NOT NULL THEN 1 ELSE 0 END), 0) AS DECIMAL(18,1)), '%'
    FROM dbo.Shipment_Details

    UNION ALL
    SELECT 3, 'Shipment Delay % (late, strict)',
           CAST(100.0 * SUM(CASE WHEN On_Time = 'Late' THEN 1 ELSE 0 END)
                / NULLIF(SUM(CASE WHEN On_Time IS NOT NULL THEN 1 ELSE 0 END), 0) AS DECIMAL(18,1)), '%'
    FROM dbo.Shipment_Details

    UNION ALL
    SELECT 4, 'Average Transit Time',
           CAST(AVG(CAST(Transit_Days AS FLOAT)) AS DECIMAL(18,1)), 'days'
    FROM dbo.Shipment_Details

    UNION ALL
    SELECT 5, 'Port Congestion Rate % (proxy: Delayed status share)',
           CAST(100.0 * SUM(CASE WHEN Shipment_Status = 'Delayed' THEN 1 ELSE 0 END)
                / NULLIF(SUM(CASE WHEN On_Time IS NOT NULL THEN 1 ELSE 0 END), 0) AS DECIMAL(18,1)), '%'
    FROM dbo.Shipment_Details

    UNION ALL
    SELECT 6, 'Warehouse Utilization % (not calculable)',
           CAST(NULL AS DECIMAL(18,1)), 'n/a'

    UNION ALL
    SELECT 7, 'Container Utilization % (proxy: Loaded + In Transit)',
           CAST(100.0 * SUM(CASE WHEN Container_Status IN ('Loaded', 'In Transit') THEN 1 ELSE 0 END)
                / COUNT(*) AS DECIMAL(18,1)), '%'
    FROM dbo.Container_Master

    UNION ALL
    SELECT 8, 'Carrier SLA Compliance % (network)',
           CAST(100.0 * SUM(CASE WHEN On_Time = 'On Time' THEN 1 ELSE 0 END)
                / NULLIF(SUM(CASE WHEN On_Time IS NOT NULL THEN 1 ELSE 0 END), 0) AS DECIMAL(18,1)), '%'
    FROM dbo.Shipment_Details

    UNION ALL
    SELECT 9, 'Transportation Cost per Shipment',
           CAST(AVG(Transportation_Cost) AS DECIMAL(18,1)), 'currency'
    FROM dbo.Cost_Analysis

    UNION ALL
    SELECT 10, 'Total Logistics Cost',
           CAST(SUM(Total_Logistics_Cost) AS DECIMAL(18,1)), 'currency'
    FROM dbo.Cost_Analysis

    UNION ALL
    SELECT 11, 'Customs Clearance Time',
           CAST(AVG(CAST(DATEDIFF(DAY, s.Shipment_Date, c.Clearance_Date) AS FLOAT)) AS DECIMAL(18,1)), 'days'
    FROM dbo.Customs_Clearance c
    JOIN dbo.Shipment_Details s ON s.Shipment_ID = c.Shipment_ID

    UNION ALL
    SELECT 12, 'Delivery Success Rate %',
           CAST(100.0 * SUM(CASE WHEN Shipment_Status = 'Delivered' THEN 1 ELSE 0 END)
                / NULLIF(SUM(CASE WHEN Shipment_Status IN ('Delivered', 'Delayed', 'Cancelled') THEN 1 ELSE 0 END), 0) AS DECIMAL(18,1)), '%'
    FROM dbo.Shipment_Details
) k
ORDER BY Ord;