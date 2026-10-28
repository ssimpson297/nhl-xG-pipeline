CREATE OR REPLACE VIEW v_team_season_xg AS
WITH shot_sides AS (
    SELECT s.season, s.game_id,
           s.shooting_team AS team,
           CASE WHEN s.shooting_team = g.home_team THEN g.away_team ELSE g.home_team END AS opponent,
           s.goal::int AS goal,
           s.xg
    FROM shots s
    JOIN games g ON g.game_id = s.game_id
    WHERE NOT g.is_playoff
),
xg_for AS (
    SELECT season, team, COUNT(DISTINCT game_id) AS games, SUM(goal) AS gf, SUM(xg) AS xgf
    FROM shot_sides GROUP BY season, team
),
xg_against AS (
    SELECT season, opponent AS team, SUM(goal) AS ga, SUM(xg) AS xga
    FROM shot_sides GROUP BY season, opponent
)
SELECT f.season,
       f.season::text || '-' || RIGHT((f.season + 1)::text, 2) AS season_label,
       f.team,
       f.games,
       f.gf,
       a.ga,
       ROUND(f.xgf::numeric, 2)             AS xgf,
       ROUND(a.xga::numeric, 2)             AS xga,
       ROUND((f.xgf - a.xga)::numeric, 2)   AS xg_diff
FROM xg_for f
JOIN xg_against a USING (season, team);