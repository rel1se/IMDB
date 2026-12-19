import pika,ssl,sys,json,time,subprocess,urllib.request as web,base64
from pathlib import Path
def connect(vhost='/streaming'):
    ctx=ssl.create_default_context(cafile='/lab/certs/ca.pem')
    return pika.BlockingConnection(pika.ConnectionParameters('rabbitmq',5671,vhost,
        pika.PlainCredentials('stream_svc','stream_pass_6'),ssl_options=pika.SSLOptions(ctx,'rabbitmq'),connection_attempts=5,retry_delay=2))
def log(i,*lines):
    print(*lines,sep='\n')
    with open(f'/lab/logs/{i}.txt','w') as f:print(*lines,sep='\n',file=f)
conn=connect()
ch=conn.channel()
ch.confirm_delivery()
def send(key,body,ex='stream.events',channel=ch,**props):
    channel.basic_publish(ex,key,body,pika.BasicProperties(delivery_mode=2,**props),mandatory=True)
def get(name):
    for _ in range(60):
        m,p,b=ch.basic_get('q.'+name)
        if m:return m,p,b.decode()
        time.sleep(.1)
    raise TimeoutError(name)
def ack(m):ch.basic_ack(m.delivery_tag)
def count(name):return ch.queue_declare('q.'+name,passive=True).method.message_count
mode=sys.argv[1]
if mode=='init':
    req=web.Request('http://rabbitmq:15672/api/overview',headers={'Authorization':'Basic '+base64.b64encode(b'admin:lab_admin_6').decode()})
    for _ in range(15):
        try:
            with web.urlopen(req) as r:version=json.load(r)['rabbitmq_version'];break
        except OSError:time.sleep(1)
    for ex,kind in [('events','topic'),('rpc','direct'),('fail','direct')]:
        ch.exchange_declare('stream.'+ex,kind,durable=True)
    routes=[('audit','events','subscription.*'),('player','events','view.start'),('trial','events','trial.end'),('bank','events','charge'),('declined','fail','declined'),('ask','rpc','ask'),('reply','rpc','reply'),('batch','events','renew.*')]
    for name,ex,key in routes:
        args={'x-dead-letter-exchange':'stream.fail','x-dead-letter-routing-key':'declined'} if name=='bank' else None
        ch.queue_declare('q.'+name,durable=True,arguments=args)
        ch.queue_bind('q.'+name,'stream.'+ex,key)
    log(1,'Management GET /api/overview: HTTP '+str(r.status)+' RabbitMQ '+version,'TLS '+conn._impl._transport._sock.version()+' /streaming',*[f'{ex:7} {key:18} -> q.{name}' for name,ex,key in routes])
    send('subscription.new','user=6 active')
    send('view.start','user=6 film=42')
    send('subscription.end','user=6 expired')
    log(2,'Before restart / publisher confirms OK',f'audit={count("audit")} player={count("player")}')
elif mode=='charge':
    send('charge',sys.argv[2])
elif mode=='test':
    lines=[f'After restart / audit={count("audit")} player={count("player")}']
    for name in ('audit','audit','player'):
        m,p,b=get(name)
        lines.append(f'{m.routing_key}: {b} persistent={p.delivery_mode==2}')
        if name=='player':
            ch.basic_nack(m.delivery_tag,requeue=True)
            m,p,b=get(name)
            assert m.redelivered
            lines.append('NACK -> redelivered='+str(m.redelivered))
        ack(m)
    log(2,Path('/lab/logs/2.txt').read_text().strip(),*lines,'ACK -> player='+str(count('player')))
elif mode=='rpc':
    for uid in [6,77]:send('ask',str(uid),'stream.rpc',reply_to='reply',correlation_id=f'R{uid}')
    for _ in range(2):
        m,p,b=get('ask')
        send(p.reply_to,'expired' if b=='6' else 'unknown','stream.rpc',correlation_id=p.correlation_id)
        ack(m)
    answers={}
    for _ in range(2):
        m,p,b=get('reply')
        answers[p.correlation_id]=b
        ack(m)
    assert answers=={'R6':'expired','R77':'unknown'}
    log(3,'RPC / q.ask -> q.reply',*[f'correlation_id={k}   status={v}' for k,v in answers.items()])
elif mode=='batch':
    tx=conn.channel()
    tx.tx_select()
    lines=[]
    for finish in [tx.tx_rollback,tx.tx_commit]:
        for step in ['invoice','access','notice']:send('renew.'+step,'user=6',channel=tx)
        finish()
        lines.append(f'{finish.__name__}: q.batch={count("batch")}')
    assert lines==['tx_rollback: q.batch=0','tx_commit: q.batch=3']
    for _ in range(3):
        m,p,b=get('batch');lines.append(m.routing_key+' '+b);ack(m)
    log(4,*lines)
elif mode=='trial':
    for result in ['approved','declined']:send('trial.end','user=6 amount=299 '+result)
    lines=[]
    def trigger(channel,m,p,b):
        subprocess.run([sys.executable,'lab.py','charge',b.decode()],check=True)
        lines.append('trial.end -> child charge -> '+b.decode())
        ack(m)
        if len(lines)==2:channel.stop_consuming()
    ch.basic_qos(prefetch_count=1)
    ch.basic_consume('q.trial',trigger,auto_ack=False)
    ch.start_consuming()
    for _ in range(2):
        m,p,b=get('bank')
        if b.endswith('declined'):ch.basic_reject(m.delivery_tag,requeue=False)
        else:ack(m)
    m,p,b=get('declined')
    reason=p.headers['x-death'][0]['reason']
    assert b.endswith('declined') and reason=='rejected'
    log(5,*lines,'q.bank remaining='+str(count('bank')),'stream.fail -> q.declined: '+b,'x-death reason='+reason)
    ack(m)
elif mode=='access':
    try:connect('/')
    except pika.exceptions.ProbableAccessDeniedError as e:log(6,'stream_svc /streaming: connected via TLS','stream_svc /: '+str(e))
    else:raise AssertionError('vhost access')
conn.close()
