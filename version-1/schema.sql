-- Author: Stanislas Dubernard
-- Based on CS50 Lecture 7 (tables, primary and foreign keys)

CREATE TABLE users (
    id INTEGER,
    username TEXT NOT NULL UNIQUE,
    hash TEXT NOT NULL,
    PRIMARY KEY(id)
);

CREATE TABLE businesses (
    id INTEGER,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    url TEXT NOT NULL,
    established INTEGER NOT NULL,
    outdated INTEGER NOT NULL,
    PRIMARY KEY(id),
    FOREIGN KEY(user_id) REFERENCES users(id)
);

-- One business can have many findings
CREATE TABLE findings (
    id INTEGER,
    business_id INTEGER NOT NULL,
    detail TEXT NOT NULL,
    PRIMARY KEY(id),
    FOREIGN KEY(business_id) REFERENCES businesses(id)
);

-- One business can have many visits
CREATE TABLE visits (
    id INTEGER,
    business_id INTEGER NOT NULL,
    visited_on TEXT NOT NULL,
    outcome TEXT NOT NULL,
    notes TEXT,
    PRIMARY KEY(id),
    FOREIGN KEY(business_id) REFERENCES businesses(id)
);
