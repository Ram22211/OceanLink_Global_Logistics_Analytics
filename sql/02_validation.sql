USE  [OceanLinkDB]

SELECT name FROM sys.tables ORDER BY name;

SELECT name, type_desc FROM sys.key_constraints WHERE type = 'UQ';

ALTER TABLE dbo.Port_Master ADD Port_Source NVARCHAR(40) NOT NULL;
IF COL_LENGTH('dbo.Port_Master', 'Port_Sourse') IS NOT NULL
    ALTER TABLE dbo.Port_Master DROP COLUMN Port_Sourse;

IF COL_LENGTH('dbo.Port_Master', 'Port_Source') IS NULL
    ALTER TABLE dbo.Port_Master ADD Port_Source NVARCHAR(40) NOT NULL;

    SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_NAME = 'Port_Master' ORDER BY ORDINAL_POSITION;

SELECT * FROM Shipment_Details


--- Validation
---1.Shipments by Status

SELECT Shipment_Status,
        COUNT(*) AS Shipments
FROM Shipment_Details
GROUP BY  Shipment_Status
ORDER BY Shipments DESC;


-- 2. Date logic (both should be 0)

SELECT
    SUM(CASE WHEN Expected_Delivery_Date < Shipment_Date THEN 1 ELSE 0 END) AS Expected_Before_Shipment,
    SUM(CASE WHEN Actual_Delivery_Date   < Shipment_Date THEN 1 ELSE 0 END) AS Actual_Before_Shipment
FROM Shipment_Details;

-- 3. Coverage (all should be 0)
SELECT
    (SELECT COUNT(*) FROM dbo.Shipment_Details s
      WHERE NOT EXISTS (SELECT 1 FROM dbo.Customs_Clearance c WHERE c.Shipment_ID = s.Shipment_ID)) AS No_Customs,
    (SELECT COUNT(*) FROM dbo.Shipment_Details s
      WHERE NOT EXISTS (SELECT 1 FROM dbo.Cost_Analysis c WHERE c.Shipment_ID = s.Shipment_ID))     AS No_Cost,
    (SELECT COUNT(*) FROM (SELECT Shipment_ID FROM dbo.Delivery_Tracking
                           GROUP BY Shipment_ID HAVING COUNT(*) <> 3) x)    
                           
-- 4. Do the cost parts add up to the total? (should be 0

SELECT COUNT(*) AS Cost_Mismatch
FROM Cost_Analysis
WHERE Customs_Cost_Missing = 0
  AND ABS(Transportation_Cost + Warehouse_Cost + Customs_Cost - Total_Logistics_Cost) > 0.01;

---5.Data quality flags
SELECT
    SUM(CAST(Shipment_Date_Invalid AS INT)) AS Invalid_Shipment_Dates,
    SUM(CAST(Status_Imputed        AS INT)) AS Status_Imputed,
    SUM(CAST(Status_Date_Conflict  AS INT)) AS Status_Date_Conflict,
    SUM(CAST(Weight_Missing        AS INT)) AS Weight_Missing,
    SUM(CAST(Actual_Date_Filled    AS INT)) AS Actual_Date_Filled,
    (SELECT SUM(CAST(Customs_Cost_Missing AS INT)) FROM dbo.Cost_Analysis) AS Customs_Cost_Missing
FROM dbo.Shipment_Details;