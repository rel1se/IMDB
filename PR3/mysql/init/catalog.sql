CREATE USER 'migrator'@'%' IDENTIFIED BY 'migrate6';
GRANT SELECT, SHOW VIEW ON streaming.* TO 'migrator'@'%';
USE streaming;
SET sql_mode='';
CREATE TABLE users(id INT PRIMARY KEY, nickname VARCHAR(40));
CREATE TABLE genres(id INT PRIMARY KEY, label VARCHAR(40));
CREATE TABLE films(id INT PRIMARY KEY, title VARCHAR(60), genre_id INT, minutes INT);
CREATE TABLE subscriptions(id INT PRIMARY KEY, user_id INT, expires DATE NOT NULL);
CREATE TABLE plays(id INT PRIMARY KEY, user_id INT, film_id INT, percent INT);
CREATE TEMPORARY TABLE seq AS WITH RECURSIVE ids AS
 (SELECT 1 i UNION ALL SELECT i+1 FROM ids WHERE i<480) SELECT * FROM ids;
INSERT INTO users SELECT i,IF(i=6,'Vera',CONCAT('U',i)) FROM seq WHERE i<=240;
INSERT INTO genres SELECT i,IF(i=7,'Drama',CONCAT('G',i)) FROM seq WHERE i<=210;
INSERT INTO films SELECT i,IF(i=42,'Mayak',CONCAT('Film',i)),IF(i=42,7,1+i%210),80+i%60 FROM seq WHERE i<=300;
INSERT INTO subscriptions SELECT i,i,IF(i%20=0,'0000-00-00','2027-05-01') FROM seq WHERE i<=240;
INSERT INTO plays SELECT i,IF(i=1,6,1+i%240),IF(i=1,42,IF(i>477,999,1+i%300)),i%101 FROM seq;
