-- =============================================================================
-- Helio Retail Systems: Distributor & Inventory Ops Command Center
-- Target Engine: PostgreSQL 15+
-- Pattern: Star Schema (4 Dimensions, 5 Fact Tables)
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS ops_analytics;
SET search_path TO ops_analytics;

-- 1. Dimension Tables
CREATE TABLE IF NOT EXISTS dim_date (
    date_key         DATE PRIMARY KEY,
    week_num         SMALLINT NOT NULL,
    week_start       DATE NOT NULL,
    year             SMALLINT NOT NULL,
    month            SMALLINT NOT NULL,
    month_name       VARCHAR(3) NOT NULL,
    quarter          VARCHAR(2) NOT NULL,
    day_of_week      VARCHAR(10) NOT NULL,
    is_weekend       BOOLEAN NOT NULL,
    promo_event      VARCHAR(60) NOT NULL DEFAULT 'None'
);

CREATE TABLE IF NOT EXISTS dim_sku (
    sku_id                   VARCHAR(16) PRIMARY KEY,
    sku_name                 VARCHAR(100) NOT NULL,
    category                 VARCHAR(40) NOT NULL,
    abc_tier                 VARCHAR(16) NOT NULL,
    mrp                      NUMERIC(10, 2) NOT NULL,
    wholesale_price          NUMERIC(10, 2) NOT NULL,
    unit_cost                NUMERIC(10, 2) NOT NULL,
    moq                      INTEGER NOT NULL CHECK (moq > 0),
    lead_time_days           SMALLINT NOT NULL,
    aging_threshold_days     SMALLINT NOT NULL,
    base_weekly_dist_demand  NUMERIC(8, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_distributor (
    distributor_id            VARCHAR(16) PRIMARY KEY,
    distributor_name          VARCHAR(100) NOT NULL,
    region                    VARCHAR(20) NOT NULL,
    city                      VARCHAR(40) NOT NULL,
    tier                      VARCHAR(12) NOT NULL,
    sla_lead_time_days        SMALLINT NOT NULL,
    reliability_score         NUMERIC(4, 3) NOT NULL,
    warehouse_capacity_units  INTEGER NOT NULL,
    active_status             VARCHAR(16) NOT NULL DEFAULT 'Active'
);

CREATE TABLE IF NOT EXISTS dim_store (
    store_id             VARCHAR(16) PRIMARY KEY,
    store_name           VARCHAR(100) NOT NULL,
    distributor_id       VARCHAR(16) NOT NULL REFERENCES dim_distributor(distributor_id),
    region               VARCHAR(20) NOT NULL,
    city                 VARCHAR(40) NOT NULL,
    channel              VARCHAR(32) NOT NULL,
    has_promoter         BOOLEAN NOT NULL,
    base_weekly_footfall INTEGER NOT NULL
);

-- 2. Fact Tables
CREATE TABLE IF NOT EXISTS fact_weekly_inventory (
    week_num                SMALLINT NOT NULL,
    week_start              DATE NOT NULL,
    distributor_id          VARCHAR(16) NOT NULL REFERENCES dim_distributor(distributor_id),
    sku_id                  VARCHAR(16) NOT NULL REFERENCES dim_sku(sku_id),
    opening_stock           INTEGER NOT NULL,
    receipts_qty            INTEGER NOT NULL,
    shipments_qty           INTEGER NOT NULL,
    gross_demand_qty        INTEGER NOT NULL,
    closing_stock           INTEGER NOT NULL,
    reserved_qty            INTEGER NOT NULL,
    in_transit_qty          INTEGER NOT NULL,
    safety_stock_qty        INTEGER NOT NULL,
    stockout_days           SMALLINT NOT NULL CHECK (stockout_days BETWEEN 0 AND 7),
    stockout_flag           BOOLEAN NOT NULL,
    avg_inventory_age_days  NUMERIC(6, 1) NOT NULL,
    aging_bucket            VARCHAR(10) NOT NULL,
    inventory_value_cost    NUMERIC(14, 2) NOT NULL,
    lost_units_est          INTEGER NOT NULL,
    PRIMARY KEY (week_start, distributor_id, sku_id)
);

CREATE TABLE IF NOT EXISTS fact_distributor_orders (
    po_id           VARCHAR(20) PRIMARY KEY,
    week_num        SMALLINT NOT NULL,
    week_start      DATE NOT NULL,
    order_date      DATE NOT NULL,
    promised_date   DATE NOT NULL,
    delivered_date  DATE NOT NULL,
    distributor_id  VARCHAR(16) NOT NULL REFERENCES dim_distributor(distributor_id),
    sku_id          VARCHAR(16) NOT NULL REFERENCES dim_sku(sku_id),
    ordered_qty     INTEGER NOT NULL CHECK (ordered_qty > 0),
    fulfilled_qty   INTEGER NOT NULL CHECK (fulfilled_qty >= 0),
    fill_rate       NUMERIC(6, 4) NOT NULL,
    delay_days      SMALLINT NOT NULL DEFAULT 0,
    otif_flag       BOOLEAN NOT NULL,
    delay_reason    VARCHAR(40) NOT NULL DEFAULT 'None',
    po_value        NUMERIC(14, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_sales_sellthrough (
    week_num            SMALLINT NOT NULL,
    week_start          DATE NOT NULL,
    store_id            VARCHAR(16) NOT NULL REFERENCES dim_store(store_id),
    distributor_id      VARCHAR(16) NOT NULL REFERENCES dim_distributor(distributor_id),
    sku_id              VARCHAR(16) NOT NULL REFERENCES dim_sku(sku_id),
    sell_in_units       INTEGER NOT NULL,
    sell_through_units  INTEGER NOT NULL,
    lost_sales_units    INTEGER NOT NULL,
    promo_active        BOOLEAN NOT NULL,
    discount_pct        NUMERIC(5, 3) NOT NULL,
    net_revenue         NUMERIC(14, 2) NOT NULL,
    gross_margin        NUMERIC(14, 2) NOT NULL,
    PRIMARY KEY (week_start, store_id, sku_id)
);

CREATE TABLE IF NOT EXISTS fact_promoter_funnel (
    week_num              SMALLINT NOT NULL,
    week_start            DATE NOT NULL,
    store_id              VARCHAR(16) NOT NULL REFERENCES dim_store(store_id),
    distributor_id        VARCHAR(16) NOT NULL REFERENCES dim_distributor(distributor_id),
    category              VARCHAR(40) NOT NULL,
    shift_hours           SMALLINT NOT NULL,
    footfall              INTEGER NOT NULL,
    engaged_count         INTEGER NOT NULL,
    demo_count            INTEGER NOT NULL,
    converted_units       INTEGER NOT NULL,
    oos_skus_encountered  SMALLINT NOT NULL,
    conversion_rate       NUMERIC(6, 4) NOT NULL,
    demo_to_sale_rate     NUMERIC(6, 4) NOT NULL,
    PRIMARY KEY (week_start, store_id, category)
);

CREATE TABLE IF NOT EXISTS fact_store_returns (
    return_id       VARCHAR(20) PRIMARY KEY,
    week_num        SMALLINT NOT NULL,
    week_start      DATE NOT NULL,
    store_id        VARCHAR(16) NOT NULL REFERENCES dim_store(store_id),
    distributor_id  VARCHAR(16) NOT NULL REFERENCES dim_distributor(distributor_id),
    sku_id          VARCHAR(16) NOT NULL REFERENCES dim_sku(sku_id),
    qty_returned    INTEGER NOT NULL CHECK (qty_returned > 0),
    return_value    NUMERIC(14, 2) NOT NULL,
    return_reason   VARCHAR(40) NOT NULL,
    disposition     VARCHAR(24) NOT NULL
);

-- 3. Performance Indexes
CREATE INDEX IF NOT EXISTS idx_pg_inv_dist_wk ON fact_weekly_inventory (distributor_id, week_num);
CREATE INDEX IF NOT EXISTS idx_pg_inv_aging ON fact_weekly_inventory (aging_bucket) WHERE aging_bucket IN ('61-90d', '90+d');
CREATE INDEX IF NOT EXISTS idx_pg_po_reason ON fact_distributor_orders (delay_reason) WHERE delay_reason <> 'None';
CREATE INDEX IF NOT EXISTS idx_pg_st_sku_wk ON fact_sales_sellthrough (sku_id, week_num);
CREATE INDEX IF NOT EXISTS idx_pg_ret_reason ON fact_store_returns (return_reason, week_num);
