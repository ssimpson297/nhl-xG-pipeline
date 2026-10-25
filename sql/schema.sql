DROP TABLE IF EXISTS shots, games, players, teams CASCADE;

CREATE TABLE teams (
    team_code   TEXT PRIMARY KEY
);

CREATE TABLE players (
    player_id   BIGINT PRIMARY KEY,
    name        TEXT NOT NULL
);

CREATE TABLE games (
    game_id     BIGINT PRIMARY KEY,          -- full NHL game id, e.g. 2008020564
    season      SMALLINT NOT NULL,           -- start year of the season
    is_playoff  BOOLEAN  NOT NULL,
    home_team   TEXT     NOT NULL REFERENCES teams(team_code),
    away_team   TEXT     NOT NULL REFERENCES teams(team_code),
    home_won    BOOLEAN
);

CREATE TABLE shots (
    shot_id        BIGINT PRIMARY KEY,       -- row number in the MoneyPuck shot file
    game_id        BIGINT   NOT NULL REFERENCES games(game_id),
    season         SMALLINT NOT NULL,
    period         SMALLINT,
    shooting_team  TEXT     NOT NULL REFERENCES teams(team_code),
    shooter_id     BIGINT   REFERENCES players(player_id),
    goalie_id      BIGINT   REFERENCES players(player_id),   -- NULL on empty-net shots
    event          TEXT,
    goal           BOOLEAN  NOT NULL,
    empty_net      BOOLEAN  NOT NULL,
    shot_type      TEXT,
    distance       REAL,
    angle          REAL,
    rebound        BOOLEAN,
    rush           BOOLEAN,
    off_wing       BOOLEAN,
    home_skaters   SMALLINT,
    away_skaters   SMALLINT,
    is_home_team   BOOLEAN,
    xg             REAL,                     -- out-of-fold xG (empty-net shots: league rate)
    xg_modelled    BOOLEAN  NOT NULL,        -- FALSE where xg is a fixed empty-net rate or missing
    xg_moneypuck   REAL
);