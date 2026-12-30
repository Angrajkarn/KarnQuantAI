from replay import *
def build():
    def rows(name):return json.loads(pd.read_csv(OUT/(name+'.csv')).round(5).to_json(orient='records'))
    data={n:rows(n) for n in ['metrics','skill','folds','rules','drift','bootstrap']}
    data['audit']=json.loads((OUT/'audit.json').read_text())
    j=pd.read_csv(OUT/'journal.csv')
    data['history']={n:json.loads(g[['entered','net','equity','qty','reason']].round(2).to_json(orient='values')) for n,g in j.groupby('model')}
    s=json.dumps(data,separators=(',',':'),allow_nan=False)
    (OUT/'summary.json').write_text(s)
    (OUT/'KarnQuantAI.html').write_text(Path('frontend/view.html').read_text().replace('__DATA__',s))
if __name__=='__main__':build()
