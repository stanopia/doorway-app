CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS businesses (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    website TEXT NOT NULL DEFAULT '',       -- blank: they don't have one
    trade TEXT NOT NULL DEFAULT '',
    reviews INTEGER NOT NULL DEFAULT 0,     -- typed in by the user
    years INTEGER NOT NULL DEFAULT 0,       -- typed in by the user
    state TEXT NOT NULL DEFAULT 'waiting',  -- waiting, checked or failed
    problem TEXT NOT NULL DEFAULT '',       -- why the page couldn't be scored
    established INTEGER NOT NULL DEFAULT 1,
    outdated INTEGER NOT NULL DEFAULT 0,
    sure TEXT NOT NULL DEFAULT 'none',
    checked_on TEXT NOT NULL DEFAULT '',
    ai_score INTEGER,                       -- NULL: no AI look
    ai_reasons TEXT NOT NULL DEFAULT '[]',
    ai_note TEXT NOT NULL DEFAULT '',       -- why there is no AI look
    photo BLOB,
    verdict TEXT NOT NULL DEFAULT ''        -- the user's own look: dated or fine
);
CREATE INDEX IF NOT EXISTS businesses_user ON businesses(user_id);

CREATE TABLE IF NOT EXISTS findings (
    id INTEGER PRIMARY KEY,
    business_id INTEGER NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
    side TEXT NOT NULL,
    code TEXT NOT NULL,
    points REAL NOT NULL,
    title TEXT NOT NULL,
    seen TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS findings_business ON findings(business_id);

CREATE TABLE IF NOT EXISTS visits (
    id INTEGER PRIMARY KEY,
    business_id INTEGER NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
    day TEXT NOT NULL,
    spoke_to TEXT NOT NULL DEFAULT '',
    outcome TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS visits_business ON visits(business_id);
