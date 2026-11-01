CREATE OR REPLACE VIEW v_player_season_xg AS
SELECT s.season,
       s.season::text || '-' || RIGHT((s.season + 1)::text, 2)  AS season_label,
       s.shooter_id,
       p.name                                                   AS player,
       STRING_AGG(DISTINCT s.shooting_team, ' / '
                  ORDER BY s.shooting_team)                     AS teams,
       COUNT(*)                                                 AS shots,
       SUM(s.goal::int)                                         AS goals,
       ROUND(SUM(s.xg)::numeric, 2)                             AS xg,
       ROUND((SUM(s.goal::int) - SUM(s.xg))::numeric, 2)        AS goals_above_xg,
       ROUND(((SUM(s.goal::int) - SUM(s.xg))
              / NULLIF(SQRT(SUM(s.xg * (1 - s.xg))), 0))::numeric, 2) AS gax_z
FROM shots s
JOIN games g   ON g.game_id   = s.game_id
JOIN players p ON p.player_id = s.shooter_id
WHERE s.xg_modelled          -- excludes empty-net shots and the few odd skater-count rows
  AND NOT g.is_playoff       -- regular season only, same as the team page
GROUP BY s.season, s.shooter_id, p.name;