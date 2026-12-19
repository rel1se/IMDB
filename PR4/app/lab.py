import psycopg,pymysql
from datetime import timezone,timedelta
m=pymysql.connect(host='mysql',user='root',password='root6',database='streaming',autocommit=True).cursor()
p=psycopg.connect('postgresql://postgres:pg6@postgres/streaming',autocommit=True)
q=p.execute
def my(sql):
    m.execute(sql)
    return m.fetchall()
def log(i,*rows):
    print(*rows,sep='\n')
    with open(f'/lab/logs/{i}.txt','w') as f:print(*rows,sep='\n',file=f)
import sys
if sys.argv[1]=='seed':
    my("create table plays(id int primary key,viewer int not null,film int not null,percent tinyint not null,local_time datetime,stamp timestamp,epoch bigint)")
    info=my('select @@sql_mode,@@time_zone')
    my('insert into plays(id,viewer,film) values(1,6,42)')
    warning=my('show warnings')
    my('insert into plays(id,viewer,film,percent) values(2,6,42,180)')
    overflow=my('show warnings')
    my('''insert into plays values
    (3,6,42,0,'0000-00-00 00:00:00',NULL,NULL),
    (4,6,42,75,'2026-06-15 12:30:00','2026-06-15 12:30:00',UNIX_TIMESTAMP('2026-06-15 12:30:00')),
    (5,6,42,-8,'2026-00-10 10:00:00',NULL,NULL)''')
    log(1,'MySQL / sql_mode, time_zone',*info,'id=1 / omitted percent',*warning,'id=2 / supplied 180',*overflow,'id, percent, local_time',*my('select id,percent,cast(local_time as char) from plays'))
if sys.argv[1]=='transfer':
    q('create table plays(id int primary key, viewer int not null,film int not null,percent smallint check(percent between 0 and 100),started timestamptz)')
    q("set time zone 'UTC'")
    for i,u,f,x,t in my('select id,viewer,film,percent,local_time from plays'):
        value=x if i!=1 and 0<=x<=100 else None
        instant=t.replace(tzinfo=timezone(timedelta(hours=3))) if hasattr(t,'tzinfo') else None
        q('insert into plays values(%s,%s,%s,%s,%s)',(i,u,f,value,instant))
    rows=q('select id,percent,started::text from plays order by id').fetchall()
    assert [r[1] for r in rows]==[None,None,0,75,None]
    log(2,'PostgreSQL / id, percent, started (UTC)',*rows,'None = SQL NULL')
if sys.argv[1]=='time':
    rows=q('select id,percent,started::text from plays order by id').fetchall()
    a,b,c=my('select cast(local_time as char),cast(stamp as char),epoch from plays where id=4')[0]
    my("set time_zone='+00:00'")
    utc=my('select cast(stamp as char) from plays where id=4')[0][0]
    match=q('select started=to_timestamp(%s), started=%s::timestamp at time zone %s from plays where id=4',(c,utc,'UTC')).fetchone()
    assert all(match)
    log(3,'MySQL / id=4','DATETIME (+03)   '+a,'TIMESTAMP (+03)  '+b,'TIMESTAMP (UTC)  '+utc,'BIGINT (seconds) '+str(c),'PostgreSQL UTC   '+rows[3][2],'matches epoch and TIMESTAMP: '+str(match))
if sys.argv[1]=='invalid':
    errors=[]
    for field,value in [('percent','180'),('started',"'0000-00-00'")]:
        try:q(f'update plays set {field}={value} where id=4')
        except psycopg.Error as e:errors.extend([f'{field} = {value}',e.sqlstate+' '+e.diag.message_primary])
    assert len(errors)==4
    log(4,*errors,'id=4 after both attempts',q('select percent,started::text from plays where id=4').fetchone())
if sys.argv[1]=='counter':
    for run in (my,q):
        run('create table counts(film int primary key,hits int)')
        run('create table notes(id int primary key,film int,foreign key(film) references counts(film) on delete cascade)')
        run('insert into counts values(42,8)')
        run('insert into notes values(1,42)')
    def state(op):
        sql='select hits,(select count(*) from notes) from counts where film=42'
        return f'{op:16} {my(sql)[0]}           {q(sql).fetchone()}'
    lines=[state('start')]
    my('insert ignore into counts values(42,99)')
    q('insert into counts values(42,99) on conflict(film) do nothing')
    lines.append(state('ignore 99'))
    my('insert into counts values(42,2) on duplicate key update hits=hits+2')
    q('insert into counts values(42,2) on conflict(film) do update set hits=counts.hits+excluded.hits')
    lines.append(state('add 2'))
    my('replace into counts values(42,15)')
    q('insert into counts values(42,15) on conflict(film) do update set hits=excluded.hits')
    lines.append(state('set 15'))
    assert my('select count(*) from notes')[0][0]==0 and q('select count(*) from notes').fetchone()[0]==1
    log(5,'film=42          MySQL            PostgreSQL','                 (hits, notes)    (hits, notes)',*lines)
