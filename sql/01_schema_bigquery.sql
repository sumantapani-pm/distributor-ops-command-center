-- =============================================================================
-- Helio Retail Systems: Distributor & Inventory Ops Command Center
-- Target Engine: Google BigQuery (Standard SQL)
-- Partitioned by week_start and clustered by distributor_id / sku_id for BI speed
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS `ops_analytics`
OPTIONS (location = "asia-south1", description = "Synthetic distributor & inventory ops warehouse");

CREATE TABLE IF NOT EXISTS `ops_analytics.dim_sku` (
  sku_id STRING NOT NULL,
  sku_name STRING NOT NULL,
  category STRING NOT NULL,
  abc_tier STRING NOT NULL,
  mrp NUMERIC,
  wholesale_price NUMERIC,
  unit_cost NUMERIC,
  moq INT64,
  lead_time_days INT64,
  aging_threshold_days INT64,
  base_weekly_dist_demand FLOAT64
);

CREATE TABLE IF NOT EXISTS `ops_analytics.dim_distributor` (
  distributor_id STRING NOT NULL,
  distributor_name STRING NOT NULL,
  region STRING NOT NULL,
  city STRING NOT NULL,
  tier STRING NOT NULL,
  sla_lead_time_days INT64,
  reliability_score FLOAT64,
  warehouse_capacity_units INT64,
  active_status STRING
);

CREATE TABLE IF NOT EXISTS `ops_analytics.dim_store` (
  store_id STRING NOT NULL,
  store_name STRING NOT NULL,
  distributor_id STRING NOT NULL,
  region STRING NOT NULL,
  city STRING NOT NULL,
  channel STRING NOT NULL,
  has_promoter BOOL,
  base_weekly_footfall INT64
);

CREATE TABLE IF NOT EXISTS `ops_analytics.fact_weekly_inventory` (
  week_num INT64,
  week_start DATE,
  distributor_id STRING,
  sku_id STRING,
  opening_stock INT64,
  receipts_qty INT64,
  shipments_qty INT64,
  gross_demand_qty INT64,
  closing_stock INT64,
  reserved_qty INT64,
  in_transit_qty INT64,
  safety_stock_qty INT64,
  stockout_days INT64,
  stockout_flag INT64,
  avg_inventory_age_days FLOAT64,
  aging_bucket STRING,
  inventory_value_cost NUMERIC,
  lost_units_est INT64
)
PARTITION BY week_start
CLUSTER BY distributor_id, sku_id;

CREATE TABLE IF NOT EXISTS `ops_analytics.fact_distributor_orders` (
  po_id STRING,
  week_num INT64,
  week_start DATE,
  order_date DATE,
  promised_date DATE,
  delivered_date DATE,
  distributor_id STRING,
  sku_id STRING,
  ordered_qty INT64,
  fulfilled_qty INT64,
  fill_rate FLOAT64,
  delay_days INT64,
  otif_flag INT64,
  delay_reason STRING,
  po_value NUMERIC
)
PARTITION BY week_start
CLUSTER BY distributor_id, delay_reason;

CREATE TABLE IF NOT EXISTS `ops_analytics.fact_sales_sellthrough` (
  week_num INT64,
  week_start DATE,
  store_id STRING,
  distributor_id STRING,
  sku_id STRING,
  sell_in_units INT64,
  sell_through_units INT64,
  lost_sales_units INT64,
  promo_active INT64,
  discount_pct FLOAT64,
  net_revenue NUMERIC,
  gross_margin NUMERIC
)
PARTITION BY week_start
CLUSTER BY distributor_id, sku_id;

CREATE TABLE IF NOT EXISTS `ops_analytics.fact_promoter_funnel` (
  week_num INT64,
  week_start DATE,
  store_id STRING,
  distributor_id STRING,
  category STRING,
  shift_hours INT64,
  footfall INT64,
  engaged_count INT64,
  demo_count INT64,
  converted_units INT64,
  oos_skus_encountered INT64,
  conversion_rate FLOAT64,
  demo_to_sale_rate FLOAT64
)
PARTITION BY week_start
CLUSTER BY distributor_id, category;

CREATE TABLE IF NOT EXISTS `ops_analytics.fact_store_returns` (
  return_id STRING,
  week_num INT64,
  week_start DATE,
  store_id STRING,
  distributor_id STRING,
  sku_id STRING,
  qty_returned INT64,
  return_value NUMERIC,
  return_reason STRING,
  disposition STRING
)
PARTITION BY week_start
CLUSTER BY distributor_id, return_reason;
