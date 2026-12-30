CREATE DATABASE OceanLinkDB

USE OceanLinkDB

---Droping in reverse order, so that the scpits can be re-run safely

IF OBJECT_ID('dbo.Cost_Analysis','U') IS NOT NULL DROP TABLE dbo.Cost_Analysis;
IF OBJECT_ID('dbo.Costoms_Clearance','U') IS NOT NULL DROP TABLE dbo.Costoms_Clearance;
IF OBJECT_ID('dbo.Delivery_Tracking','U') IS NOT NULL DROP TABLE dbo.Delivery_Tracking;
IF OBJECT_ID('dbo.Shipment_Details','U') IS NOT NULL DROP TABLE dbo.Shipment_Details;
IF OBJECT_ID('dbo.Cost_Analysis','U') IS NOT NULL DROP TABLE dbo.Cost_Analysis;
IF OBJECT_ID('dbo.Vessel_Schedule','U') IS NOT NULL DROP TABLE dbo.Vessel_Schedule;
IF OBJECT_ID('dbo.Warehouse_Master','U') IS NOT NULL DROP TABLE dbo.Warehouse_Master;
IF OBJECT_ID('dbo.Container_Master','U') IS NOT NULL DROP TABLE dbo.Container_Master;
IF OBJECT_ID('dbo.Customer_Master','U') IS NOT NULL DROP TABLE dbo.Customer_Master;
IF OBJECT_ID('dbo.Carrier_Master','U') IS NOT NULL DROP TABLE  dbo.Carrier_Master;
IF OBJECT_ID('dbo.Port_Master','U') IS NOT NULL DROP TABLE  dbo.Port_Master;


CREATE TABLE dbo.Port_Master
( Port_ID VARCHAR(10) NOT NULL  PRIMARY KEY,
  Port_Name NVARCHAR(100) NOT NULL,
  Country NVARCHAR(60) NOT NULL,
  Port_Type NVARCHAR(30) NOT NULL,
  Port_Status NVARCHAR(20) NOT NULL,
  Port_Sourse NVARCHAR(40) NOT NULL,
  );
CREATE TABLE dbo.Carrier_Master
( Carrier_ID VARCHAR(10) NOT NULL PRIMARY KEY,
Carrier_Name NVARCHAR(100) NOT NULL,
Carrier_Type NVARCHAR(50) NOT NULL,
Contact_Details NVARCHAR(150) NULL,
Service_Status NVARCHAR(30) NOT NULL
);



CREATE TABLE dbo.Customer_Master (
    Customer_ID      VARCHAR(10)   NOT NULL  PRIMARY KEY,
    Customer_Name    NVARCHAR(150) NOT NULL,
    Customer_Type    NVARCHAR(30)  NOT NULL,
    Contact_Details  NVARCHAR(150) NULL,
    Customer_Status  NVARCHAR(20)  NOT NULL,
    City             NVARCHAR(60)  NOT NULL,
    Country          NVARCHAR(60)  NOT NULL,
);

CREATE TABLE dbo.Container_Master (
    Container_ID      VARCHAR(10)  NOT NULL  PRIMARY KEY,
    Container_Number  VARCHAR(15)  NOT NULL,
    Container_Type    NVARCHAR(50) NOT NULL,
    Capacity          INT          NULL,
    Container_Status  NVARCHAR(30) NOT NULL,
);

CREATE TABLE dbo.Warehouse_Master (
    Warehouse_ID      VARCHAR(10)   NOT NULL PRIMARY KEY,
    Warehouse_Name    NVARCHAR(100) NOT NULL,
    Storage_Capacity  INT           NULL,
    Warehouse_Type    NVARCHAR(50)  NOT NULL,
    City              NVARCHAR(60)  NOT NULL,
    Country           NVARCHAR(60)  NOT NULL,
);

CREATE TABLE dbo.Vessel_Schedule (
    Voyage_ID            VARCHAR(10)   NOT NULL  PRIMARY KEY,
    Vessel_ID            VARCHAR(10)   NOT NULL,
    Vessel_Name          NVARCHAR(100) NOT NULL,
    Carrier_ID           VARCHAR(10)   NOT NULL,
    Origin_Port_ID       VARCHAR(10)   NOT NULL,
    Destination_Port_ID  VARCHAR(10)   NOT NULL,
    Departure_Date       DATE          NOT NULL,
    Arrival_Date         DATE          NULL,
    Vessel_Status        NVARCHAR(20)  NOT NULL,
    Voyage_Days          INT           NULL,
    Status_Stale         BIT           NOT NULL,
    Ambiguous_Route      BIT           NOT NULL,
    CONSTRAINT FK_Vessel_Carrier  FOREIGN KEY (Carrier_ID)          REFERENCES dbo.Carrier_Master (Carrier_ID),
    CONSTRAINT FK_Vessel_Origin   FOREIGN KEY (Origin_Port_ID)      REFERENCES dbo.Port_Master (Port_ID),
    CONSTRAINT FK_Vessel_Dest     FOREIGN KEY (Destination_Port_ID) REFERENCES dbo.Port_Master (Port_ID)
);

CREATE TABLE dbo.Shipment_Details (
    Shipment_ID             VARCHAR(12)   NOT NULL PRIMARY KEY,
    Shipment_Date           DATE          NULL,
    Customer_ID             VARCHAR(10)   NOT NULL,
    Container_ID            VARCHAR(10)   NOT NULL,
    Carrier_ID              VARCHAR(10)   NOT NULL,
    Origin_Port_ID          VARCHAR(10)   NOT NULL,
    Destination_Port_ID     VARCHAR(10)   NOT NULL,
    Vessel_ID               VARCHAR(10)   NOT NULL,
    Shipment_Weight         DECIMAL(12,2) NULL,
    Shipment_Status         NVARCHAR(20)  NOT NULL,
    Expected_Delivery_Date  DATE          NOT NULL,
    Actual_Delivery_Date    DATE          NULL,
    Shipment_Date_Invalid   BIT           NOT NULL,
    Actual_Date_Filled      BIT           NOT NULL,
    Status_Imputed          BIT           NOT NULL,
    Status_Date_Conflict    BIT           NOT NULL,
    Weight_Missing          BIT           NOT NULL,
    Voyage_ID               VARCHAR(10)   NOT NULL,
    Route                   VARCHAR(20)   NOT NULL,
    Transit_Days            INT           NULL,
    Delay_Days              INT           NULL,
    On_Time                 VARCHAR(10)   NULL,
    CONSTRAINT FK_Ship_Customer  FOREIGN KEY (Customer_ID)         REFERENCES dbo.Customer_Master (Customer_ID),
    CONSTRAINT FK_Ship_Container FOREIGN KEY (Container_ID)        REFERENCES dbo.Container_Master (Container_ID),
    CONSTRAINT FK_Ship_Carrier   FOREIGN KEY (Carrier_ID)          REFERENCES dbo.Carrier_Master (Carrier_ID),
    CONSTRAINT FK_Ship_Origin    FOREIGN KEY (Origin_Port_ID)      REFERENCES dbo.Port_Master (Port_ID),
    CONSTRAINT FK_Ship_Dest      FOREIGN KEY (Destination_Port_ID) REFERENCES dbo.Port_Master (Port_ID),
    CONSTRAINT FK_Ship_Voyage    FOREIGN KEY (Voyage_ID)           REFERENCES dbo.Vessel_Schedule (Voyage_ID)
);

CREATE TABLE dbo.Delivery_Tracking (
    Tracking_ID         VARCHAR(12)  NOT NULL  PRIMARY KEY,
    Shipment_ID         VARCHAR(12)  NOT NULL,
    Current_Location    NVARCHAR(30) NOT NULL,
    Delivery_Status     NVARCHAR(30) NOT NULL,
    Event_Date          DATE         NULL,
    Location_Type       VARCHAR(10)  NOT NULL,
    Event_Date_Missing  BIT          NOT NULL,
    Date_Out_Of_Order   BIT          NOT NULL,
    CONSTRAINT FK_Track_Shipment FOREIGN KEY (Shipment_ID) REFERENCES dbo.Shipment_Details (Shipment_ID)
);

CREATE TABLE dbo.Customs_Clearance (
    Clearance_ID            VARCHAR(12)   NOT NULL PRIMARY KEY,
    Shipment_ID             VARCHAR(12)   NOT NULL,
    Clearance_Status        NVARCHAR(20)  NOT NULL,
    Clearance_Date          DATE          NULL,
    Customs_Fee             DECIMAL(14,2) NULL,
    Fee_Missing             BIT           NOT NULL,
    Clearance_Date_Missing  BIT           NOT NULL,
    CONSTRAINT UQ_Customs_Shipment  UNIQUE (Shipment_ID),
    CONSTRAINT FK_Customs_Shipment  FOREIGN KEY (Shipment_ID) REFERENCES dbo.Shipment_Details (Shipment_ID)
);

CREATE TABLE dbo.Cost_Analysis (
    Cost_ID                VARCHAR(12)   NOT NULL PRIMARY KEY,
    Shipment_ID            VARCHAR(12)   NOT NULL,
    Transportation_Cost    DECIMAL(14,2) NOT NULL,
    Warehouse_Cost         DECIMAL(14,2) NOT NULL,
    Customs_Cost           DECIMAL(14,2) NULL,
    Total_Logistics_Cost   DECIMAL(14,2) NOT NULL,
    Customs_Cost_Missing   BIT           NOT NULL,
    CONSTRAINT UQ_Cost_Shipment UNIQUE (Shipment_ID),
    CONSTRAINT FK_Cost_Shipment FOREIGN KEY (Shipment_ID) REFERENCES dbo.Shipment_Details (Shipment_ID)
);

GO