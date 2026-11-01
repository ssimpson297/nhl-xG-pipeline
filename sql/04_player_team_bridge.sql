CREATE OR REPLACE VIEW v_player_season_team AS
SELECT s.season::text || '-' || s.shooter_id::text AS player_season_key,
       s.shooting_team                              AS team,
       COUNT(*)                                     AS shots_with_team
FROM shots s
JOIN games g ON g.game_id = s.game_id
WHERE s.xg_modelled AND NOT g.is_playoff AND s.shooter_id IS NOT NULL
GROUP BY 1, 2;