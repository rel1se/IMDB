SELECT typo.typo('-  Начало   фильма "Маяк" -  в 20:00.') AS before;
INSERT INTO typo.typo_rules(pattern, replace_by)
VALUES (' +', ' ') RETURNING id, pattern, seeded;
SELECT typo.typo('-  Начало   фильма "Маяк" -  в 20:00.') AS after;
SELECT last_value, is_called FROM typo.typo_rules_id_seq;
