-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Node: Products
CREATE TABLE IF NOT EXISTS products (
    product_id SERIAL PRIMARY KEY,
    product_name VARCHAR(100) UNIQUE NOT NULL
);

-- Node: Components (linked to Products)
CREATE TABLE IF NOT EXISTS components (
    component_id SERIAL PRIMARY KEY,
    component_name VARCHAR(100) NOT NULL,
    product_id INTEGER REFERENCES products(product_id),
    UNIQUE (product_id, component_name)
);

-- Node: Batches
CREATE TABLE IF NOT EXISTS batches (
    batch_id SERIAL PRIMARY KEY,
    batch_code VARCHAR(50) UNIQUE NOT NULL,
    supplier_name VARCHAR(100) NOT NULL
);

-- Node: Tickets (The central transaction event)
CREATE TABLE IF NOT EXISTS tickets (
    ticket_id SERIAL PRIMARY KEY,
    ticket_code VARCHAR(50) UNIQUE NOT NULL,
    customer_id VARCHAR(50),
    date TIMESTAMP NOT NULL,
    purchase_date TIMESTAMP,
    product_id INTEGER REFERENCES products(product_id),
    component_id INTEGER REFERENCES components(component_id),
    batch_id INTEGER REFERENCES batches(batch_id),
    severity VARCHAR(20) NOT NULL,
    region VARCHAR(50) NOT NULL,
    description TEXT NOT NULL,
    cleaned_text TEXT,
    description_vector vector(384),
    is_repeat BOOLEAN DEFAULT FALSE,
    is_anomaly_pattern BOOLEAN DEFAULT FALSE,
    days_to_resolve INTEGER
);

-- Indexes for search performance
CREATE INDEX IF NOT EXISTS idx_tickets_product ON tickets(product_id);
CREATE INDEX IF NOT EXISTS idx_tickets_component ON tickets(component_id);
CREATE INDEX IF NOT EXISTS idx_tickets_batch ON tickets(batch_id);
CREATE INDEX IF NOT EXISTS idx_tickets_date ON tickets(date);
