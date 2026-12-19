import os,json,pika,psycopg
from fastapi import FastAPI
app=FastAPI(title='Mayak catalog')
def database():
    return psycopg.connect('postgresql://postgres:pg6@db/postgres')
def broker():
    return pika.BlockingConnection(pika.URLParameters('amqp://demo:demo6@bus:5672/%2F'))
@app.get('/films/{film}')
def check(film:int):
    with database() as db:
        row=db.execute('select title,active from films where id=%s',(film,)).fetchone()
    return dict(node=os.environ['NODE'],id=film,title=row[0] if row else None,available=bool(row and row[1]))
@app.delete('/films/{film}')
def remove(film:int):
    with database() as db:
        changed=db.execute('update films set active=false where id=%s and active returning id',(film,)).fetchone()
    if changed:
        conn=broker()
        ch=conn.channel()
        ch.confirm_delivery()
        ch.basic_publish('removed','',json.dumps({'event':'removed','film':film}),pika.BasicProperties(delivery_mode=2),mandatory=True)
        conn.close()
    return check(film)
