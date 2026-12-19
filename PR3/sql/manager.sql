SELECT current_user,title FROM films WHERE id=42;
BEGIN;
UPDATE films SET minutes=110 WHERE id=42;
ROLLBACK;
SELECT * FROM users;
SELECT * FROM raw.users;
SELECT * FROM plays;
SELECT * FROM subscriptions;
