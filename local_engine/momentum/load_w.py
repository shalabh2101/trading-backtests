import json,glob,pandas as pd
D='/tmp/claude-tool-results/aa9181fa-d149-5bca-830a-47fafd029b16/'
files=sorted(glob.glob(D+'mcp-Robinhood-get_equity_historicals-17962402*.txt'))
C,H,L={},{},{}; empty=[]
for f in files:
    for r in json.loads(open(f).read())['data']['results']:
        bars=[b for b in r['bars'] if not b.get('interpolated')]
        if len(bars)<10: empty.append(r['symbol']); continue
        df=pd.DataFrame(bars); idx=pd.to_datetime(df.begins_at).dt.tz_localize(None)
        for D_,k in [(C,'close_price'),(H,'high_price'),(L,'low_price')]: D_[r['symbol']]=pd.Series(df[k].astype(float).values,index=idx)
for name,D_ in [('close',C),('high',H),('low',L)]:
    pd.DataFrame(D_).sort_index().to_pickle(f'w_{name}.pkl')
c=pd.DataFrame(C); print(len(files),'files', c.shape, c.index.min(), c.index.max()); print('no data:',len(empty),empty)
