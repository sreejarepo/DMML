CREATE TABLE users (
    visitorid BIGINT PRIMARY KEY,
    user_total_events INT,
    user_unique_items INT,
    user_avg_event_weight FLOAT
);

CREATE TABLE items (
    itemid BIGINT PRIMARY KEY,
    item_interaction_count INT,
    item_total_score FLOAT,
    item_avg_score FLOAT,
    popularity_score FLOAT,
    sentiment_score FLOAT
);

CREATE TABLE interactions (
    visitorid BIGINT,
    itemid BIGINT,
    interaction_score FLOAT,
    event_count INT,
    recency_days INT,
    PRIMARY KEY (visitorid, itemid)
);
