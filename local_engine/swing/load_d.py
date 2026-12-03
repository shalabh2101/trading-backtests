import json,glob,os,pandas as pd
D='/tmp/claude-tool-results/aa9181fa-d149-5bca-830a-47fafd029b16/'
files=[f for f in glob.glob(D+'mcp-Robinhood-get_equity_historicals-*.txt') if 1796240807000<=int(os.path.basename(f).split('-')[3])<=1796240861000]
P={k:{} for k in 'ohlcv'}
for f in sorted(files):
    for r in json.loads(open(f).read())['data']['results']:
        b=[x for x in r['bars'] if not x.get('interpolated')]
        if len(b)<50: continue
        idx=pd.to_datetime([x['begins_at'] for x in b]).tz_localize(None)
        for k,n in zip('ohlcv',['open_price','high_price','low_price','close_price','volume']):
            P[k][r['symbol']]=pd.Series([float(x[n]) for x in b],index=idx)
for k in P: pd.DataFrame(P[k]).sort_index().to_pickle(f'd_{k}.pkl')
c=pd.DataFrame(P['c']); print(len(files),'files',c.shape,c.index.min().date(),c.index.max().date())
