CREATE SCHEMA typo;
CREATE EXTENSION typo SCHEMA typo;
SELECT extname, extversion, extnamespace::regnamespace AS schema,
       extrelocatable FROM pg_extension WHERE extname='typo';
SELECT * FROM typo.typo_rules ORDER BY id;
