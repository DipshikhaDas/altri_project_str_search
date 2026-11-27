CREATE TABLE IF NOT EXISTS markets (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    state TEXT NOT NULL,
    setting TEXT NOT NULL,
    typical_traveler TEXT NOT NULL,
    annual_appreciation NUMERIC NOT NULL,
    land_value_pct NUMERIC NOT NULL,
    towns JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS deals (
    id TEXT PRIMARY KEY,
    address TEXT NOT NULL,
    city TEXT NOT NULL,
    state TEXT NOT NULL,
    purchase_price NUMERIC NOT NULL,
    bedrooms INTEGER,
    baths NUMERIC NOT NULL,
    lot_acres NUMERIC,
    turnkey BOOLEAN NOT NULL,
    interest_rate NUMERIC NOT NULL,
    closing_cost_pct NUMERIC NOT NULL,
    annual_opex NUMERIC NOT NULL,
    est_year1_tax_savings NUMERIC NOT NULL,
    analyst_notes TEXT NOT NULL,
    approved_at DATE NOT NULL,
    market_id TEXT REFERENCES markets (id),
    setup_items JSONB NOT NULL,
    revenue JSONB NOT NULL,
    comps JSONB NOT NULL,
    highlights JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS clients (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    budget_range TEXT NOT NULL,
    budget NUMERIC NOT NULL,
    budget_flexibility TEXT NOT NULL,
    down_payment_pct NUMERIC NOT NULL,
    cohost_fee_pct NUMERIC NOT NULL,
    main_focus TEXT NOT NULL,
    renovation_appetite TEXT NOT NULL,
    wants_turnkey BOOLEAN NOT NULL,
    min_bedrooms INTEGER NOT NULL,
    notes TEXT NOT NULL,
    onboarded_at DATE NOT NULL,
    market_preferences JSONB NOT NULL,
    avoid_markets JSONB NOT NULL,
    setting_rank JSONB NOT NULL,
    wow_factors JSONB NOT NULL,
    preferred_market_ids JSONB NOT NULL,
    avoid_market_ids JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS feedback (
    id SERIAL PRIMARY KEY,
    client_id TEXT NOT NULL REFERENCES clients (id),
    deal_id TEXT NOT NULL REFERENCES deals (id),
    reaction TEXT NOT NULL CHECK (reaction IN ('up', 'down')),
    comment TEXT,
    created_at DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS call_summaries (
    id SERIAL PRIMARY KEY,
    client_id TEXT NOT NULL REFERENCES clients (id),
    call_date DATE NOT NULL,
    summary TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS client_signals (
    client_id TEXT PRIMARY KEY REFERENCES clients (id),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    signals JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS data_issues (
    id SERIAL PRIMARY KEY,
    record_id TEXT NOT NULL,
    field TEXT NOT NULL,
    raw_value TEXT NOT NULL,
    note TEXT NOT NULL
);
