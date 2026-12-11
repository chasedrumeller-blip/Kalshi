import os,time,json,sqlite3,urllib.request,datetime,math
DB=os.getenv('DB','/data/paper.db')
API='https://api.elections.kalshi.com/trade-api/v2'
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'BTC-paper-research/1.0'}),timeout=20) as r: return json.load(r)
def now(): return datetime.datetime.now(datetime.timezone.utc)
def price(v):
    try: return float(v)
    except (ValueError,TypeError): return None
os.makedirs(os.path.dirname(DB) or '.',exist_ok=True)
c=sqlite3.connect(DB)
c.execute('CREATE TABLE IF NOT EXISTS trades (ticker TEXT PRIMARY KEY, day TEXT, side TEXT, cost REAL, fee REAL, payout REAL, probability REAL)'); c.commit()
def tick():
    for ticker,side in c.execute('SELECT ticker,side FROM trades WHERE payout IS NULL').fetchall():
        m=get(API+'/markets/'+ticker)['market']; result=m.get('result')
        if result in ('yes','no') and m.get('status') in ('finalized','settled'):
            c.execute('UPDATE trades SET payout=? WHERE ticker=?',(float(result==side),ticker)); c.commit()
    balance=20+c.execute('SELECT COALESCE(SUM(COALESCE(payout,0)-cost-fee),0) FROM trades').fetchone()[0]
    day=now().date().isoformat()
    daily=c.execute('SELECT COALESCE(SUM(COALESCE(payout,0)-cost-fee),0) FROM trades WHERE day=?',(day,)).fetchone()[0]
    if balance<11 or daily<=-2: return
    if c.execute('SELECT COUNT(*) FROM trades WHERE payout IS NULL').fetchone()[0]: return
    markets=get(API+'/markets?series_ticker=KXBTC15M&status=open&limit=100')['markets']
    candles=get('https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=60')
    rows=sorted(candles,key=lambda x:x[0]); closes=[float(x[4]) for x in rows if x[0]+60<=now().timestamp()]
    if len(closes)<31 or now().timestamp()-rows[-1][0]>180: return
    returns=[math.log(b/a) for a,b in zip(closes[-31:-1],closes[-30:])]; mean=sum(returns)/len(returns); sd=math.sqrt(sum((x-mean)**2 for x in returns)/(len(returns)-1))
    for m in markets:
        ticker=m['ticker']; strike=price(m.get('floor_strike')); end=datetime.datetime.fromisoformat(m['close_time'].replace('Z','+00:00')); minutes=(end-now()).total_seconds()/60
        if not strike or not 2<=minutes<=10 or m.get('strike_type') not in ('greater','greater_or_equal'): continue
        if c.execute('SELECT 1 FROM trades WHERE ticker=?',(ticker,)).fetchone(): continue
        z=(math.log(closes[-1]/strike)+max(-sd,min(sd,mean))*minutes)/(max(sd,0.0003)*math.sqrt(minutes)); p=0.5*(1+math.erf(z/math.sqrt(2)))
        candidates=[]
        for side,prob in [('yes',p),('no',1-p)]:
            ask=price(m.get(side+'_ask_dollars'))
            if ask is None or not 0<ask<1: continue
            fee=math.ceil(7*ask*(1-ask))/100
            if ask+fee<=1 and prob-ask-fee>=0.12: candidates.append((prob-ask-fee,side,ask,fee,prob))
        if candidates:
            _,side,ask,fee,prob=max(candidates); c.execute('INSERT INTO trades VALUES (?,?,?,?,?,NULL,?)',(ticker,day,side,ask,fee,prob)); c.commit(); print('PAPER',ticker,side,ask,fee,prob,flush=True); break
    print('Paper available balance',round(balance,2),flush=True)
if __name__=='__main__':
    while True:
        try: tick()
        except Exception as e: print('Skipped cycle:',type(e).__name__,str(e),flush=True)
        time.sleep(30)
