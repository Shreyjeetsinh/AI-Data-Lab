"""Product definitions, form contracts and reproducible sample inputs."""
from datetime import date,timedelta
import random
import math

from projects import library,brief,vision,support,match,demand,churn,segments,experiment,markets

handlers = {m.__name__.split('.')[-1]:m.run for m in
            [library,brief,vision,support,match,demand,churn,segments,experiment,markets]}


def csv(header,rows):
    return header+'\n'+'\n'.join(','.join(map(str,row)) for row in rows)


def samples():
    rng=random.Random(82)
    start=date(2025,1,1)
    days=[start+timedelta(days=i) for i in range(365)]
    sales = csv('date,units',[(day, round(145+i*.2+22*math.sin(i*math.tau/30)+
                         58*(day.weekday()>4)+rng.gauss(0,11))) for i,day in enumerate(days)])
    prices=[]
    for symbol in ('SAMPLE-A','SAMPLE-B','SAMPLE-C'):
        close = 100
        for day in days:
            if day.weekday()<5:
                close*=math.exp(rng.gauss(.0003,.013))
                prices.append((day,symbol,round(close,2)))
    orders=[]
    for i in range(90):
        age,span,n,amount=[(0,120,12,180),(40,290,3,50),(140,200,8,100),(0,25,2,30)][i%4]
        for offset in rng.sample(range(age,age+span),rng.randint(1+n//2,n)):
            orders.append((f"C{i+1:03}",days[-1-offset],rng.randint(amount//2,amount*2)))
    shop=['Linen journal','Graph notebook','Sketch pad','Ink pen','Graphite set','Brass nib',
          'Desk light','Reading lamp','Cable clip','Travel case','Canvas tote','Card holder',
          'Steel flask','Glass bottle','Ceramic cup','Tea pot']
    tags=['linen paper writing','grid paper writing','drawing paper graphite','writing ink metal',
          'drawing pencils graphite','writing ink brass','light studio desk','light book desk',
          'desk accessories','travel storage canvas','travel bag canvas','travel storage leather',
          'travel drink steel','drink water glass','drink tea ceramic','drink tea ceramic kitchen']
    events=[]
    for i in range(1,121):
        group=shop[4*(i%4):4*(i%4)+6]
        events.extend((f"S{i}",item) for item in rng.sample(group,3)+rng.sample(shop,1))
    return sales,csv('date,symbol,close',prices),csv('customer,date,amount',orders),csv('item,description',zip(shop,tags)),csv('shopper,item',events)


sales,prices,orders,items,events=samples()
source="""Returns policy
Unused goods can be returned within 21 days of delivery. Keep your original packing slip.

Shipping
Standard orders leave the warehouse within two business days. Express shipping is available at checkout.

Returns process
Start a return in your account. The store sends a prepaid label after approval. Original shipping charges are excluded."""
notes="""April pilot
The onboarding team reduced setup time from 45 minutes to 28 minutes after replacing the kickoff call with a guided checklist.

Customer interviews
Eight of 12 teams said they still needed help importing records. The checklist had no sample CSV.

Next launch
The support team recommends adding an import template and measuring completed imports seven days after signup."""
catalog = [
("Document answers","Find a passage, check its source and ask a follow-up.","Find answer",
 [("question","Question","text","How long do I have to return unused goods?"),("source","Source material","document",source)]),
("Research briefs","Turn a question and a set of notes into a cited brief.","Create brief",
 [("goal","Research questions","area","What changed in onboarding? What import problems remain? What should the next launch include?"),("source","Research notes","document",notes)]),
("Crossing counter","Trace bright objects in a clip and count crossings in each direction.","Track objects",
 [("video","Clip · first 12 seconds at most","video",""),("line","Line position · 8 to 120 px","number",64),("threshold","Brightness · 1 to 255","number",170),("fps","Samples per second · 1 to 10","number",8)]),
("Order desk","Check a delivery or request a return for a verified account.","Send message",
 [("order","Order number","text","A1042"),("message","Message","area","Where is my order?")]),
("Product matching","Balance browsing history and product similarity, then test the ranking.","Rank products",
 [("shopper","Shopper ID","text","S2"),("weight","Browsing weight · %","number",60),("diversity","Diversity penalty · %","number",12),
 ("catalog","Product catalogue","csv",items),("events","Browsing events · oldest first","csv",events)]),
("Demand forecast","Compare three models against actual sales and plan the next period.","Forecast demand",
 [("days","Forecast days · 7 to 56","number",28),("series","Daily unit sales","csv",sales)]),
("Churn drivers","Score accounts and inspect the factors behind each estimate.","Score accounts",
 [("accounts","Accounts to score","csv","id,months,tickets,inactive_days,monthly_fee,annual\nC11,3,5,12,79,0\nC30,22,0,3,50,1\nC41,13,4,9,100,0"),
 ("training","Training history · optional","csv","")]),
("Customer segments","Group buyers by recency, frequency and spend.","Group buyers",
 [("groups","Group count · 0 selects automatically","number",0),("orders","Transactions","csv",orders)]),
("A/B test","Measure conversion lift and plan the next experiment.","Compare versions",
 [("visits_a","Visitors · A","number",6200),("wins_a","Conversions · A","number",616),("visits_b","Visitors · B","number",6180),("wins_b","Conversions · B","number",712),("mde","Planning lift · percentage points","number",1.5)]),
("NSE backtest","Compare two trading rules with buy and hold using adjusted closes.","Run backtest",
 [("fast","Fast window","number",10),("slow","Slow window","number",40),("cost","Cost per trade · basis points","number",10),("prices","Adjusted prices","csv",prices)])]
tools={k:dict(id=k,index=i,title=t,summary=s,action=a,fields=f) for i,(k,(t,s,a,f)) in enumerate(zip(handlers,catalog),1)}


def defaults(k):
    return {key:v for key,_,_,v in tools[k]['fields']}
