import sys, re, json
import pandas as pd, numpy as np
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, classification_report
from sklearn.pipeline import make_pipeline, make_union

src, out = sys.argv[1], sys.argv[2]
d = pd.read_csv(src)
n_raw = len(d)
d = d.drop_duplicates('tweet_id')
d = d.drop_duplicates(['text','name','tweet_created'])
n_clean = len(d)
ts = pd.to_datetime(d.tweet_created.str[:19])  # already local -0800 (PST)
d['created_pst'] = ts
d['date'] = ts.dt.date
d['hour'] = ts.dt.hour
d['weekday'] = ts.dt.day_name()
t = d.text.fillna('')
d['text_len'] = t.str.len()
d['n_mentions'] = t.str.count(r'@\w+')
d['has_hashtag'] = t.str.contains(r'#\w+')
d['has_url'] = t.str.contains(r'http')
d['clean_text'] = t.str.replace(r'http\S+','',regex=True).str.replace(r'@\w+','',regex=True).str.strip()
d['retweeted'] = d.retweet_count>0
d['negativereason'] = d.negativereason.fillna('')

# --- sentiment models
y = d.airline_sentiment
Xtr, Xte, ytr, yte = train_test_split(d.clean_text, y, test_size=0.2, random_state=42, stratify=y)
sia = SentimentIntensityAnalyzer()
def vlab(s):
    c = sia.polarity_scores(s)['compound']
    return 'positive' if c>=0.05 else ('negative' if c<=-0.05 else 'neutral')
v_pred = Xte.map(vlab)
vec = make_union(TfidfVectorizer(ngram_range=(1,2),min_df=2,sublinear_tf=True),
                 TfidfVectorizer(analyzer='char_wb',ngram_range=(2,5),min_df=3,sublinear_tf=True))
clf = make_pipeline(vec, LogisticRegression(max_iter=2000,C=3,class_weight='balanced'))
clf.fit(Xtr,ytr); m_pred = clf.predict(Xte)
base = (yte=='negative').mean()
metrics = dict(
  baseline_acc=base,
  vader_acc=accuracy_score(yte,v_pred), vader_f1=f1_score(yte,v_pred,average='macro'),
  model_acc=accuracy_score(yte,m_pred), model_f1=f1_score(yte,m_pred,average='macro'),
  report=classification_report(yte,m_pred,output_dict=True), n_test=len(yte))
# score all rows out-of-fold-free: fit on train, predict all (flag split)
d['split'] = np.where(d.index.isin(Xte.index),'test','train')
d['vader_compound'] = d.clean_text.map(lambda s: sia.polarity_scores(s)['compound'])
d['model_sentiment'] = clf.predict(d.clean_text)
d['model_neg_prob'] = clf.predict_proba(d.clean_text)[:, list(clf.classes_).index('negative')]
d['sent_score'] = d.airline_sentiment.map({'negative':-1,'neutral':0,'positive':1})

# --- KPIs
air = d.groupby('airline').agg(tweets=('tweet_id','size'),
    neg_share=('sent_score',lambda s:(s==-1).mean()),
    pos_share=('sent_score',lambda s:(s==1).mean()),
    retweets=('retweet_count','sum'), rt_rate=('retweeted','mean'))
air['net_sentiment'] = air.pos_share-air.neg_share
air = air.sort_values('net_sentiment')
sent = d.groupby('airline_sentiment').agg(tweets=('tweet_id','size'),rt_rate=('retweeted','mean'),
    rt_mean=('retweet_count','mean'),share=('tweet_id',lambda s:len(s)/len(d)))
neg = d[d.airline_sentiment=='negative']
reasons = neg[neg.negativereason!="Can't Tell"].negativereason.value_counts(normalize=True)
reasons_air = pd.crosstab(neg.airline, neg.negativereason, normalize='index')
feat = {k: d.groupby(k).retweeted.mean().to_dict() for k in ['has_hashtag','has_url']}
daily = d.groupby(['date','airline']).agg(tweets=('tweet_id','size'),
    negative=('sent_score',lambda s:(s==-1).sum()),neutral=('sent_score',lambda s:(s==0).sum()),
    positive=('sent_score',lambda s:(s==1).sum()),retweets=('retweet_count','sum')).reset_index()
daily['net_sentiment'] = (daily.positive-daily.negative)/daily.tweets
hourly = d.groupby('hour').agg(tweets=('tweet_id','size'),neg_share=('sent_score',lambda s:(s==-1).mean())).reset_index()

# --- write outputs
cols = ['tweet_id','created_pst','date','hour','weekday','airline','airline_sentiment','airline_sentiment_confidence',
 'sent_score','negativereason','retweet_count','retweeted','text_len','n_mentions','has_hashtag','has_url',
 'vader_compound','model_sentiment','model_neg_prob','split','user_timezone','text']
d[cols].to_csv(f'{out}/tweets_clean.csv',index=False)
daily.to_csv(f'{out}/daily_airline_summary.csv',index=False)
r = neg.groupby(['airline','negativereason']).size().rename('tweets').reset_index()
r['share_of_airline_negatives'] = r.tweets/r.groupby('airline').tweets.transform('sum')
r.to_csv(f'{out}/complaint_drivers.csv',index=False)
air.reset_index().to_csv(f'{out}/airline_scorecard.csv',index=False)
hourly.to_csv(f'{out}/hourly_volume.csv',index=False)
res = dict(n_raw=n_raw,n_clean=n_clean,date_min=str(ts.min()),date_max=str(ts.max()),
  neg_share=(y=='negative').mean(),pos_share=(y=='positive').mean(),neu_share=(y=='neutral').mean(),
  net_sentiment=((y=='positive').mean()-(y=='negative').mean()),
  rt_rate=d.retweeted.mean(), metrics=metrics, airline=air.round(4).to_dict('index'),
  sent=sent.round(4).to_dict('index'), reasons=reasons.round(4).to_dict(),
  reasons_air=reasons_air.round(3).to_dict('index'), feat=feat,
  peak_hour=hourly.sort_values('tweets').iloc[-1].to_dict())
json.dump(res, open(f'{out}/kpis.json','w'), indent=1, default=str)
print(json.dumps({k:v for k,v in res.items() if k not in('reasons_air',)}, indent=1, default=str)[:6000])
