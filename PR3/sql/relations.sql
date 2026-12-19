SELECT conrelid::regclass AS child,pg_get_constraintdef(oid) AS link FROM pg_constraint WHERE contype='f';
SELECT p.id,u.nickname,f.title,g.label FROM plays p JOIN users u ON u.id=p.user_id JOIN films f ON f.id=p.film_id JOIN genres g ON g.id=f.genre_id WHERE p.id=1;
