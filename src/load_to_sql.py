"""Load data/shots_with_xg.csv.gz into PostgreSQL: teams, players, games, shots."""
import io
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

engine = create_engine(URL.create(
    "postgresql+psycopg2",
    username=os.environ["PGUSER"],
    password=os.environ["PGPASSWORD"],
    host=os.environ["PGHOST"],
    port=int(os.environ["PGPORT"]),
    database=os.environ["PGDATABASE"],
))


def copy_df(df, table):
    """Bulk-load a DataFrame with COPY (NaN/NA are written as empty fields = NULL)."""
    cols = ", ".join(df.columns)
    buf = io.StringIO()
    df.to_csv(buf, index=False, header=False)
    buf.seek(0)
    raw = engine.raw_connection()
    try:
        cur = raw.cursor()
        cur.copy_expert(f"COPY {table} ({cols}) FROM STDIN WITH (FORMAT csv)", buf)
        raw.commit()
    finally:
        raw.close()


def main():
    df = pd.read_csv(ROOT / "data" / "shots_with_xg.csv.gz")
    print(f"Read {len(df):,} shots")

    # MoneyPuck switched from dotted codes to standard ones after the 2020 season
    TEAM_CODE_FIX = {"L.A": "LAK", "N.J": "NJD", "S.J": "SJS", "T.B": "TBL"}
    for c in ["teamCode", "homeTeamCode", "awayTeamCode"]:
        df[c] = df[c].replace(TEAM_CODE_FIX)

    # Full NHL game id, and 'no goalie / no shooter' (0) -> missing
    df["game_id_full"] = df["season"] * 1_000_000 + df["game_id"]
    for c in ["goalieIdForShot", "shooterPlayerId"]:
        df[c] = df[c].mask(df[c].eq(0))

    # --- dimension tables ---
    teams = pd.DataFrame({"team_code": pd.concat(
        [df["teamCode"], df["homeTeamCode"], df["awayTeamCode"]]).dropna().unique()})

    shooters = df[["shooterPlayerId", "shooterName"]].set_axis(["player_id", "name"], axis=1)
    goalies = df[["goalieIdForShot", "goalieNameForShot"]].set_axis(["player_id", "name"], axis=1)
    players = pd.concat([shooters, goalies]).dropna().drop_duplicates("player_id", keep="last")
    players["player_id"] = players["player_id"].astype("int64")

    games = (df.groupby("game_id_full")
               .agg(season=("season", "first"), is_playoff=("isPlayoffGame", "first"),
                    home_team=("homeTeamCode", "first"), away_team=("awayTeamCode", "first"),
                    home_won=("homeTeamWon", "first"))
               .reset_index().rename(columns={"game_id_full": "game_id"}))
    for c in ["season", "is_playoff", "home_won"]:
        games[c] = games[c].astype("Int64")

    # --- fact table ---
    shots = pd.DataFrame({
        "shot_id": df["shot_id"], "game_id": df["game_id_full"], "season": df["season"],
        "period": df["period"], "shooting_team": df["teamCode"],
        "shooter_id": df["shooterPlayerId"], "goalie_id": df["goalieIdForShot"],
        "event": df["event"], "goal": df["goal"], "empty_net": df["shotOnEmptyNet"],
        "shot_type": df["shotType"], "distance": df["shotDistance"], "angle": df["shotAngle"],
        "rebound": df["shotRebound"], "rush": df["shotRush"], "off_wing": df["offWing"],
        "home_skaters": df["homeSkatersOnIce"], "away_skaters": df["awaySkatersOnIce"],
        "is_home_team": df["isHomeTeam"], "xg": df["xg"], "xg_modelled": df["xg_modelled"],
        "xg_moneypuck": df["xGoal"],
    })
    int_cols = ["shot_id", "game_id", "season", "period", "shooter_id", "goalie_id", "goal",
                "empty_net", "rebound", "rush", "off_wing", "home_skaters", "away_skaters",
                "is_home_team", "xg_modelled"]
    for c in int_cols:                      # nullable ints write as 1/0/empty, which Postgres accepts
        shots[c] = shots[c].astype("Int64")

    # --- create tables, then load parents before children ---
    with engine.begin() as conn:
        conn.execute(text((ROOT / "sql" / "schema.sql").read_text()))

    copy_df(teams, "teams")
    copy_df(players, "players")
    copy_df(games, "games")
    for season, chunk in shots.groupby("season"):
        copy_df(chunk, "shots")
        print(f"  loaded season {season}: {len(chunk):,} shots")

    # --- indexes after the load ---
    with engine.begin() as conn:
        for stmt in [
            "CREATE INDEX idx_shots_game ON shots (game_id)",
            "CREATE INDEX idx_shots_shooter ON shots (shooter_id)",
            "CREATE INDEX idx_shots_goalie ON shots (goalie_id)",
            "CREATE INDEX idx_shots_season_team ON shots (season, shooting_team)",
        ]:
            conn.execute(text(stmt))

    # --- verify ---
    with engine.connect() as conn:
        for t in ["teams", "players", "games", "shots"]:
            n = conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()
            print(f"{t}: {n:,} rows")
    print(f"CSV had {len(df):,} shots; shots table should match.")


if __name__ == "__main__":
    main()