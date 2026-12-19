select (select count(*) from users) users,(select count(*) from genres) genres,(select count(*) from films) films,(select count(*) from subscriptions) subs,(select count(*) from plays) plays;
select * from subscriptions where id=20;
select * from plays where id=480;