import json,glob,re,pandas as pd
D='/tmp/claude-tool-results/aa9181fa-d149-5bca-830a-47fafd029b16/'
def parse(path):
    t=open(path).read()
    if t.lstrip().startswith('['): t=json.loads(t)[0]['text']
    return json.loads(t)['data']['results']
eq=parse(glob.glob(D+'mcp-Robinhood-get_equity_historicals-*.txt')[0])
for r in eq:
    df=pd.DataFrame([b for b in r['bars'] if not b.get('interpolated')])
    df['date']=pd.to_datetime(df.begins_at).dt.date
    out=df[['date','open_price','high_price','low_price','close_price']].astype({'open_price':float,'high_price':float,'low_price':float,'close_price':float})
    out.columns=['date','o','h','l','c']; out.to_csv(f"data/{r['symbol']}_daily.csv",index=False)
    print(r['symbol'],len(out),out.date.min(),out.date.max())
vix=[]
for p in glob.glob(D+'mcp-Robinhood-get_index_historicals-*.txt')+[D+'toolu_01WVUbzw1pPD2zv98rpkNw98-3c7ab53e.json']:
    for r in parse(p):
        vix+= [b for b in r['bars'] if not b.get('interpolated')]
v=pd.DataFrame(vix); v['date']=pd.to_datetime(v.begins_at).dt.date
v=v.drop_duplicates('date').sort_values('date')[['date','close_value']].rename(columns={'close_value':'vix'})
v['vix']=v.vix.astype(float); v.to_csv('data/VIX_daily.csv',index=False)
print('VIX',len(v),v.date.min(),v.date.max(),v.vix.describe().round(1).to_dict())
