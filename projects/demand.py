"""Daily forecast, rolling evaluation and empirical uncertainty bands."""
from datetime import date,timedelta
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from .common import require, report, number, chart, rows, table


def predict(y,h):
    t = np.arange(len(y)+h)
    features = np.column_stack([t,np.eye(7)[t%7],np.sin(t*2*np.pi/30),np.cos(t*2*np.pi/30)])
    def fit(model):
        return model.fit(features[:-h],y).predict(features[-h:]).clip(0)
    return np.vstack([np.resize(y[-7:],h),fit(Ridge(alpha=1)),
                      fit(RandomForestRegressor(n_estimators=48,min_samples_leaf=2,random_state=3,n_jobs=1))])


def run(d):
    series = [(date.fromisoformat(day),number(n)) for day,n in rows(d['series'],'date,units',2500)]
    h = number(d['days'],7,56,True)
    require(len(series)>=28+3*h,"Provide at least 28 days plus three full evaluation windows.")
    require(all((b[0]-a[0]).days==1 for a,b in zip(series,series[1:])),"Use consecutive daily dates in ascending order.")
    y = np.array([b for _,b in series])
    errors = []
    for l in [3,2,1]:
        end = len(y)-l*h
        estimate = predict(y[:end],h)
        errors.append(estimate-y[end:end+h])
    err = np.array(errors)
    mae = np.abs(err).mean((0,2))
    idx = int(mae.argmin())
    names = ['Weekly repeat','Seasonal ridge','Random forest']
    future = predict(y,h)[idx]
    radius = np.quantile(abs(err[:,idx,:]),.9)
    dates = [(series[-1][0]+timedelta(days=i+1)).isoformat() for i in range(h)]
    pred = np.round(future,1)
    scores = [[v,round(float(mae[j]),2),round(float(np.sqrt((err[:,j,:]**2).mean())),2),
               round(float(abs(err[-1,j]).mean()),2)] for j,v in enumerate(names)]
    return report(f"{names[idx]} has the lowest average error",
        f"Three expanding training windows, each followed by {h} unseen days. The chart shows the last test window. Future bands use the 90th percentile of historical absolute errors, with no coverage guarantee.",
        {"Next period":f"{future.sum():,.0f} units","Daily MAE":f"{mae[idx]:.2f}","History":f"{len(y)} days","Horizon":f"{h} days"},
        chart=chart([x[0].isoformat() for x in series[-h:]],Actual=y[-h:],Forecast=estimate[idx]),
        tables=[table("Model comparison","Method|Mean MAE|RMSE|Last MAE",scores),
                table("Forward plan","Date|Forecast|Low|High",[[day,float(v),round(max(0,float(v-radius)),1),round(float(v+radius),1)] for day,v in zip(dates,pred)]),
                table("Last evaluation","Date|Observed|Predicted",[[str(day),v,round(float(p),2)] for (day,v),p in zip(series[-h:],estimate[idx])])])
