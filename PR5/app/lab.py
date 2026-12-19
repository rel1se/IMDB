import json,sys,time,urllib.request as http
import pymongo,psycopg
db=pymongo.MongoClient('mongodb://mongo:27017/?replicaSet=rs0').streaming
pg=psycopg.connect('postgresql://postgres:pg6@postgres/streaming',autocommit=True)
q=pg.execute
def log(step,*lines):
    print(*lines,sep='\n')
    with open('/lab/logs/'+step+'.txt','w') as f: print(*lines,sep='\n',file=f)
def api(path,data=None):
    req=http.Request('http://connect:8083/connectors/'+path,data,
        {'Content-Type':'application/json'},method='PUT' if data else 'GET')
    return json.load(http.urlopen(req,timeout=20))
def wait(test):
    for _ in range(120):
        try:
            if test():return
        except OSError:
            pass
        time.sleep(1)
    raise RuntimeError('Timeout')
def status(role):
    s=api(role+'/status')
    if any(t['state']=='FAILED' for t in s['tasks']):raise RuntimeError(s)
    return s['connector']['state']=='RUNNING' and bool(s['tasks']) and all(t['state']=='RUNNING' for t in s['tasks'])
def play(i):
    return dict(_id=i,play_id=i,viewer=6,film=42,percent=25)
def row(i):
    return q('select * from plays where play_id=%s',(i,)).fetchone()
def tags(doc):
    a=doc['tags']
    return sorted(set(a if isinstance(a,list) else [a]))
phase=sys.argv[1]
if phase=='load':
    db.users.insert_many([dict(_id=i,name='Vera' if i==6 else f'U{i}',prefs={'lang':'ru'}) for i in range(1,241)])
    db.films.insert_many([dict(_id=i,title='Mayak' if i==42 else f'Film{i}',tags=['sea','drama','sea'] if i==42 else 'sport' if i%20==0 else ['family','music']) for i in range(1,251)])
    db.plays.insert_many([dict(_id=i,play_id=i,viewer=i,film=i,percent=i%101) for i in range(1,221)])
    log('1','MongoDB / streaming',*[c+': '+str(db[c].count_documents({})) for c in ['users','films','plays']],str(db.films.find_one({'_id':42})),str(db.films.find_one({'_id':20})))
elif phase=='transfer':
    q('''create table users(id int primary key,name text,prefs jsonb);
        create table films(id int primary key,title text);
        create table film_tags(film int references films,tag text,primary key(film,tag));
        create table plays(play_id int primary key,viewer int not null references users,
          film int not null references films,percent int check(percent between 0 and 100));
        create role cdc_writer login password 'cdc6';
        grant select,insert,update on plays to cdc_writer;
        create view history as select play_id,name,title,percent from plays
         join users on viewer=users.id join films on film=films.id''')
    with pg.transaction():
        for u in db.users.find():q('insert into users values(%s,%s,%s)',(u['_id'],u['name'],json.dumps(u['prefs'])))
        for f in db.films.find():
            q('insert into films values(%s,%s)',(f['_id'],f['title']))
            for t in tags(f):q('insert into film_tags values(%s,%s)',(f['_id'],t))
        for v in db.plays.find():q('insert into plays values(%s,%s,%s,%s)',(v['_id'],v['viewer'],v['film'],v['percent']))
    log('2','PostgreSQL / SELECT * FROM film_tags WHERE film IN (20,42)',*q('select * from film_tags where film in(20,42) order by 1,2').fetchall(),'SELECT * FROM users WHERE id=6',q('select * from users where id=6').fetchone(),'plays: '+str(q('select count(*) from plays').fetchone()[0]))
elif phase=='cdc':
    for r in ['source','sink']:
        wait(lambda:api(r+'/config',open(r+'.json','rb').read()))
        wait(lambda:status(r))
    assert not row(901)
    db.plays.insert_one(play(901))
    wait(lambda:row(901)==(901,6,42,25))
    log('3',*[r+' task: '+api(r+'/status')['tasks'][0]['state'] for r in ['source','sink']],'MongoDB -> mayak.streaming.plays -> PostgreSQL','INSERT MongoDB '+str(play(901)),'SELECT * FROM history WHERE play_id=901',q('select * from history where play_id=901').fetchone())
elif phase=='update':
    db.plays.update_one({'_id':901},{'$set':{'percent':80}})
    wait(lambda:row(901)==(901,6,42,80))
    log('4','MongoDB update 901: percent 25 -> 80','PostgreSQL / play_id, viewer, film, percent',row(901),'rows for 901: '+str(q('select count(*) from plays where play_id=901').fetchone()[0]))
elif phase=='offline':
    db.plays.insert_one(play(902))
    assert not row(902)
    log('5','Connect stopped','MongoDB: '+str(db.plays.find_one({'_id':902})),'PostgreSQL 902: '+str(row(902)))
else:
    wait(lambda:status('source') and status('sink') and row(902))
    lines=['Connect restarted / PostgreSQL 902: '+str(row(902))]
    for table,expected in [('users',[(u['_id'],u['name'],u['prefs']) for u in db.users.find()]),('films',[(f['_id'],f['title']) for f in db.films.find()]),('film_tags',[(f['_id'],t) for f in db.films.find() for t in tags(f)]),('plays',[(v['play_id'],v['viewer'],v['film'],v['percent']) for v in db.plays.find()])]:
        actual=q('select * from '+table).fetchall()
        assert sorted(expected)==sorted(actual)
        lines.append(f'{table:12} expected {len(expected)}   actual {len(actual)}   all fields OK')
    log('6',*lines)
