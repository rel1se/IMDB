from api import *
import sys,time,urllib.request as http
def request(host='gate',method='GET',path='/films/42'):
    return json.load(http.urlopen(http.Request('http://'+host+path,method=method),timeout=4))
def log(i,*lines):
    print(*lines,sep='\n')
    with open(f'/lab/logs/{i}.txt','w') as f:print(*lines,sep='\n',file=f)
conn=broker()
ch=conn.channel()
ch.confirm_delivery()
mode=sys.argv[1]
if mode=='start':
    with database() as db:
        db.execute("create table films(id int primary key,title text,active boolean); insert into films values(42,'Mayak',true)")
    spec=request('east:8000',path='/openapi.json')
    json.dump(spec,open('/lab/logs/openapi.json','w'),indent=2)
    log(1,'OpenAPI '+spec['openapi'],*[f'{k} {list(v)}' for k,v in spec['paths'].items()],'GET http://east:8000/films/42',request('east:8000'),'GET http://west:8000/films/42',request('west:8000'))
    nodes=[request()['node'] for _ in range(8)]
    assert nodes.count('east')==4
    log(2,'GET http://gate/films/42 x 8',*['request %d -> %s'%(i+1,n) for i,n in enumerate(nodes)])
    ch.exchange_declare('removed','fanout',durable=True)
    for name in ['player','search']:
        ch.queue_declare(name,durable=True)
        ch.queue_bind(name,'removed')
    for name in ['ask','reply']:ch.queue_declare(name,durable=True)
elif mode=='send':
    try:request('east:8000')
    except OSError as e:error=str(e)
    else:raise AssertionError('east still online')
    log(3,'east stopped / direct GET: '+error,'gateway GET /films/42',*[request() for _ in range(3)])
    ch.basic_publish('','ask','42',pika.BasicProperties(correlation_id='req6',reply_to='reply',delivery_mode=2),mandatory=True)
    log(4,'sender -> ask / film=42 correlation_id=req6','ask pending='+str(ch.queue_declare('ask',passive=True).method.message_count))
elif mode=='worker':
    m,p,b=ch.basic_get('ask')
    data=request(path='/films/'+b.decode())
    ch.basic_publish('',p.reply_to,json.dumps(data),pika.BasicProperties(correlation_id=p.correlation_id,delivery_mode=2),mandatory=True)
    ch.basic_ack(m.delivery_tag)
    log(5,'worker -> reply / '+p.correlation_id,'reply pending='+str(ch.queue_declare('reply',passive=True).method.message_count))
else:
    m,p,b=ch.basic_get('reply')
    assert p.correlation_id=='req6' and json.loads(b)['available']
    log(6,'new client / correlation_id='+p.correlation_id,b.decode())
    ch.basic_ack(m.delivery_tag)
    lines=['DELETE /films/42',request(method='DELETE')]
    for name in ['player','search']:
        m,p,b=ch.basic_get(name)
        assert json.loads(b)=={'event':'removed','film':42}
        lines.append(name+' <- '+b.decode())
        ch.basic_ack(m.delivery_tag)
    after=request()
    assert not after['available']
    log(7,*lines,'GET /films/42',after)
conn.close()
