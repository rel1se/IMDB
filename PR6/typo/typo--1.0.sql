\echo Use "CREATE EXTENSION typo" to load this file. \quit
CREATE TABLE typo_rules (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    pattern text NOT NULL,
    replace_by text NOT NULL,
    seeded boolean NOT NULL DEFAULT false
);
GRANT SELECT ON typo_rules TO PUBLIC;
INSERT INTO typo_rules(pattern, replace_by, seeded) VALUES
    ('(^|\s)"(\S)',   '\1«\2', true),
    ('(\S)"(\s|$)',   '\1»\2', true),
    ('(^|\s)-(\s|$)', '\1--\2', true);

CREATE FUNCTION typo(INOUT s text) AS $$
DECLARE
    r record;
BEGIN
    FOR r IN
        SELECT pattern, replace_by
        FROM @extschema@.typo_rules
        ORDER BY id
    LOOP
        s := regexp_replace(s, r.pattern, r.replace_by, 'g');
    END LOOP;
END;
$$ LANGUAGE plpgsql STABLE;

SELECT pg_extension_config_dump('typo_rules', 'WHERE NOT seeded');
SELECT pg_extension_config_dump('typo_rules_id_seq', '');
