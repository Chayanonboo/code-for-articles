import sys, json, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
o=sys.argv[1]; k=json.load(open(f'{o}/kpis.json'))
NEG,NEU,POS,BLUE='#ec4647','#bdbdbd','#257de0','#257de0'
TXT,SEC='#191919','#666666'
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#cccccc',
 'axes.labelcolor':SEC,'xtick.color':SEC,'ytick.color':TXT,'axes.titleweight':'bold','axes.titlesize':12,'axes.titlelocation':'left'})
def save(f,name): f.tight_layout(); f.savefig(f'{o}/charts/{name}.png',dpi=160); plt.close(f)
import os; os.makedirs(f'{o}/charts',exist_ok=True)
# 1 sentiment mix by airline
a=pd.read_csv(f'{o}/airline_scorecard.csv').sort_values('net_sentiment')
f,ax=plt.subplots(figsize=(8,3.8)); y=range(len(a)); l=0
neu=1-a.neg_share-a.pos_share
for v,c,lab in [(a.neg_share,NEG,'Negative'),(neu,NEU,'Neutral'),(a.pos_share,POS,'Positive')]:
    ax.barh(list(y),v,left=l,color=c,edgecolor='white',linewidth=2,label=lab,height=.65); l=l+v
for i,(n,s) in enumerate(zip(a.neg_share,a.net_sentiment)):
    ax.text(n/2,i,f'{n:.0%}',va='center',ha='center',color='white',fontsize=9,fontweight='bold')
    ax.text(1.01,i,f'NSS {s*100:+.0f}',va='center',fontsize=9,color=TXT)
ax.set_yticks(list(y),[f'{n} ({t:,})' for n,t in zip(a.airline,a.tweets)]); ax.set_xlim(0,1.12)
ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1)); ax.set_xticks([0,.25,.5,.75,1])
ax.set_title('Sentiment mix by airline (sorted by Net Sentiment Score)')
ax.legend(ncol=3,loc='upper center',bbox_to_anchor=(.45,-.1),frameon=False); save(f,'1_sentiment_by_airline')
# 2 complaint drivers
r=pd.Series(k['reasons']).sort_values()
f,ax=plt.subplots(figsize=(8,3.8)); ax.barh(r.index,r.values,color=NEG,height=.6)
for i,v in enumerate(r.values): ax.text(v+.004,i,f'{v:.1%}',va='center',fontsize=9)
ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1)); ax.grid(axis='x',color='#eeeeee'); ax.set_axisbelow(True)
ax.set_title('What drives negative tweets (share of negatives with a known reason)'); save(f,'2_complaint_drivers')
# 3 engagement by sentiment
s=pd.DataFrame(k['sent']).T.loc[['negative','neutral','positive']]
f,ax=plt.subplots(figsize=(6,3.4)); ax.bar(s.index.str.title(),s.rt_rate,color=[NEG,NEU,POS],width=.55)
for i,v in enumerate(s.rt_rate): ax.text(i,v+.002,f'{v:.1%}',ha='center',fontsize=10,fontweight='bold')
ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1)); ax.grid(axis='y',color='#eeeeee'); ax.set_axisbelow(True)
ax.set_title('Retweet rate by sentiment (% of tweets retweeted ≥1×)'); save(f,'3_retweet_rate_by_sentiment')
# 4 model comparison
m=k['metrics']; lab=['Majority baseline','VADER (lexicon)','TF-IDF + LogReg']
acc=[m['baseline_acc'],m['vader_acc'],m['model_acc']]
f,ax=plt.subplots(figsize=(6,3.4)); ax.bar(lab,acc,color=['#d6d6d6','#d6d6d6',BLUE],width=.55)
for i,v in enumerate(acc): ax.text(i,v+.01,f'{v:.1%}',ha='center',fontweight='bold')
ax.set_ylim(0,1); ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1))
ax.set_title(f'Sentiment accuracy on held-out test set (n={m["n_test"]:,})'); save(f,'4_model_accuracy')
# 5 daily volume by sentiment (full days only)
d=pd.read_csv(f'{o}/daily_airline_summary.csv'); d=d[(d.date>'2015-02-16')&(d.date<'2015-02-24')]
g=d.groupby('date')[['negative','neutral','positive']].sum(); g.index=pd.to_datetime(g.index).strftime('%a %d')
f,ax=plt.subplots(figsize=(8,3.6)); b=0
for c,col in [('negative',NEG),('neutral',NEU),('positive',POS)]:
    ax.bar(g.index,g[c],bottom=b,color=col,edgecolor='white',linewidth=2,width=.6,label=c.title()); b=b+g[c]
ax.grid(axis='y',color='#eeeeee'); ax.set_axisbelow(True); ax.legend(frameon=False,ncol=3,loc='upper left')
ax.annotate('American Airlines tweets\nonly present from Feb 22',xy=(5,3050),xytext=(2.2,2500),fontsize=8.5,color=SEC,arrowprops=dict(arrowstyle='-',color=SEC))
ax.set_ylim(0,3500); ax.set_title('Daily tweet volume by sentiment, Feb 17–23 2015'); save(f,'5_daily_volume')
