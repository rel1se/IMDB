SELECT id, pattern, replace_by, seeded
FROM typo.typo_rules ORDER BY id;
SELECT last_value, is_called FROM typo.typo_rules_id_seq;
SELECT typo.typo('-  Начало   фильма "Маяк" -  в 20:00.') AS restored;
DO $$
BEGIN
 IF (SELECT count(*) FROM typo.typo_rules) <> 4 OR
    (SELECT count(*) FROM typo.typo_rules WHERE seeded) <> 3 OR
    (SELECT last_value FROM typo.typo_rules_id_seq) <> 4 OR
    typo.typo('-  Начало   фильма "Маяк" -  в 20:00.')
       IS DISTINCT FROM '-- Начало фильма «Маяк» -- в 20:00.'
 THEN RAISE EXCEPTION 'Restore check failed'; END IF;
END $$;
