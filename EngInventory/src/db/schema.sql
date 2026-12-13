PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    role          TEXT NOT NULL CHECK (role IN ('Admin', 'Student', 'Faculty')),
    password_hash TEXT NOT NULL,
    salt          TEXT NOT NULL,
    full_name     TEXT NOT NULL DEFAULT '',
    id_number     TEXT NOT NULL DEFAULT '',
    created_at    TEXT NOT NULL DEFAULT '',
    email         TEXT NOT NULL DEFAULT '',
    birthdate     TEXT NOT NULL DEFAULT '',
    city          TEXT NOT NULL DEFAULT '',
    contact       TEXT NOT NULL DEFAULT '',
    photo_filename TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS items (
    item_id            TEXT PRIMARY KEY,
    name               TEXT NOT NULL,
    category           TEXT NOT NULL,
    quantity           INTEGER NOT NULL CHECK (quantity >= 0),
    available          INTEGER NOT NULL CHECK (available >= 0 AND available <= quantity),
    image_filename     TEXT,
    thumbnail_filename TEXT,
    manufacturer       TEXT NOT NULL DEFAULT '',
    model              TEXT NOT NULL DEFAULT '',
    serial_number      TEXT NOT NULL DEFAULT '',
    condition          TEXT NOT NULL DEFAULT 'Good' CHECK (condition IN ('Good', 'Damaged', 'Lost')),
    storage_location   TEXT NOT NULL DEFAULT '',
    date_acquired      TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS loans (
    loan_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id     TEXT NOT NULL REFERENCES items(item_id) ON DELETE CASCADE ON UPDATE CASCADE,
    borrower    TEXT NOT NULL,
    borrowed_on TEXT NOT NULL,
    due_on      TEXT NOT NULL,
    returned_on TEXT,
    condition   TEXT CHECK (condition IN ('Good', 'Damaged', 'Lost')),
    role        TEXT NOT NULL DEFAULT '',
    purpose     TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_loans_returned ON loans(returned_on);
CREATE INDEX IF NOT EXISTS idx_loans_item_id ON loans(item_id);

CREATE TABLE IF NOT EXISTS waitlist (
    entry_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id   TEXT NOT NULL REFERENCES items(item_id) ON DELETE CASCADE ON UPDATE CASCADE,
    borrower  TEXT NOT NULL,
    queued_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_waitlist_item_entry ON waitlist(item_id, entry_id);

CREATE TABLE IF NOT EXISTS audit_logs (
    log_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp      TEXT NOT NULL,
    actor_username TEXT NOT NULL,
    action         TEXT NOT NULL CHECK (action IN ('ADD', 'BORROW', 'RETURN', 'UNDO_RETURN', 'DELETE', 'WAITLIST', 'BACKUP', 'RESTORE', 'LOGIN', 'LOGOUT', 'EXPORT', 'UPDATE')),
    target_type    TEXT NOT NULL,
    target_id      TEXT NOT NULL,
    details        TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_audit_logs_timestamp ON audit_logs(timestamp);

CREATE TABLE IF NOT EXISTS rejected_requests (
    request_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id     TEXT NOT NULL REFERENCES items(item_id) ON DELETE CASCADE ON UPDATE CASCADE,
    borrower    TEXT NOT NULL,
    queued_at   TEXT NOT NULL,
    rejected_at TEXT NOT NULL,
    rejected_by TEXT NOT NULL DEFAULT ''
);
