-- Campus Print Desk: fictional orders, services, and pending pickup changes.
-- Author: Minh Nguyen

CREATE TABLE IF NOT EXISTS print_orders (
    order_id      TEXT PRIMARY KEY,
    customer      TEXT NOT NULL,
    document_name TEXT NOT NULL,
    service       TEXT NOT NULL,
    status        TEXT NOT NULL,
    pickup_date   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS services (
    name        TEXT PRIMARY KEY,
    price       REAL NOT NULL,
    price_unit  TEXT NOT NULL,
    description TEXT NOT NULL
);

-- Keep this table empty at setup; AUTOINCREMENT requests are not seed data.
CREATE TABLE IF NOT EXISTS change_requests (
    number   INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT NOT NULL,
    new_value TEXT NOT NULL,
    status   TEXT NOT NULL DEFAULT 'waiting'
);

INSERT OR IGNORE INTO services (name, price, price_unit, description) VALUES
    ('black-and-white printing', 0.10, 'per page',
     'Single-sided black-and-white printing on letter paper.'),
    ('color printing', 0.50, 'per page',
     'Single-sided color printing on letter paper.'),
    ('spiral binding', 3.00, 'per document',
     'Spiral binding for a document of up to 100 sheets.'),
    ('lamination', 1.50, 'per sheet',
     'Lamination for one letter-size sheet.'),
    ('poster printing', 12.00, 'per poster',
     'One 18-by-24-inch color poster.');

INSERT OR IGNORE INTO print_orders
    (order_id, customer, document_name, service, status, pickup_date) VALUES
    ('P100', 'Dana Cruz', 'essay.pdf', 'black-and-white printing', 'ready', '2026-11-23'),
    ('P101', 'Sam Okafor', 'slides.pdf', 'color printing', 'processing', '2026-11-24'),
    ('P102', 'Lee Park', 'report.pdf', 'spiral binding', 'queued', '2026-11-25'),
    ('P103', 'Ana Silva', 'certificate.pdf', 'lamination', 'ready', '2026-11-23'),
    ('P104', 'Max Duarte', 'club-poster.pdf', 'poster printing', 'processing', '2026-11-24');
