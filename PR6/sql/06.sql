INSERT INTO typo.typo_rules(pattern, replace_by)
VALUES ('\.\.\.', '…') RETURNING id, pattern, replace_by, seeded;
SELECT typo.typo('Скоро...   Фильм "Маяк" - в кино...') AS result;
DO $$
BEGIN
 IF NOT EXISTS (SELECT FROM typo.typo_rules WHERE id=5 AND NOT seeded)
    OR typo.typo('Скоро...   Фильм "Маяк" - в кино...')
       IS DISTINCT FROM 'Скоро… Фильм «Маяк» -- в кино…'
 THEN RAISE EXCEPTION 'Rule check failed'; END IF;
END $$;
