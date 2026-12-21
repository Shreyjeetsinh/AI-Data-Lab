"""Equal opening allocations; no cross-asset rebalancing or future information."""
from datetime import date
import numpy as np
from .common import require, number, rows, report, table, chart


def signals(prices,fast,slow):
    def mean(window):
        cs = np.vstack([np.zeros(prices.shape[1]),np.cumsum(prices,axis=0)])
        return (cs[window:]-cs[:-window])/window
    long = mean(slow)
    short = mean(fast)[slow-fast:]
    trend = (short>long).astype(float)
    revert = (prices[slow-1:]<.98*long).astype(float)
    return [np.ones_like(trend),trend,revert]


def simulate(prices,positions,fee):
    # Decision at t-1, fill at t close, earn only the subsequent return.
    target = positions[:-2]
    turnover = abs(np.diff(target,axis=0,prepend=np.zeros_like(target[:1])))
    ret = prices[2:]/prices[1:-1]-1
    growth = (1-fee*turnover)*(1+target*ret)
    equity = np.vstack([np.ones(prices.shape[1]),np.cumprod(growth,axis=0)]).mean(axis=1)
    change = np.diff(equity)/equity[:-1]
    vol = change.std()
    sharpe = float(change.mean()/vol*np.sqrt(252)) if vol>1e-10 else None
    return equity,[f"{equity[-1]-1:+.2%}",f"{equity[-1]**(252/len(change))-1:+.2%}",
                   f"{(equity/np.maximum.accumulate(equity)-1).min():.2%}",
                   f"{sharpe:.2f}" if sharpe is not None else "n/a",int(turnover.sum())]


def run(d):
    assets = {}
    for day,symbol,close in rows(d['prices'],'date,symbol,close'):
        key = date.fromisoformat(day)
        series = assets.setdefault(symbol,{})
        require(key not in series,"Only one adjusted close per date and symbol.")
        series[key] = number(close,.01,1e7)
    fast = number(d['fast'],2,120,True)
    slow = number(d['slow'],fast+1,252,True)
    fee = number(d['cost'],0,500)/10000
    dates = sorted(next(iter(assets.values())))
    require(all(set(dates)==set(a) for a in assets.values()),"Align the trading dates across symbols.")
    require(len(dates)>=slow+30,"Add at least 30 prices beyond the slow window.")
    p = np.array([[s[t] for s in assets.values()] for t in dates])
    lines,summary = {},[]
    for name,pos in zip(['Hold','Trend','Reversion'],signals(p,fast,slow)):
        eq,stats = simulate(p[slow-1:],pos,fee)
        lines[name] = eq*100
        summary.append([name]+stats)
    return report("Growth of 100 across "+str(len(assets))+" symbol(s)",
        "Educational simulation. Signals fill at the following close. Trend holds when the fast mean exceeds the slow mean. Reversion holds below 98% of the slow mean. Costs apply on each change, including entry. Open positions are marked at the last close. Annual figures assume 252 sessions and zero cash yield.",
        {"Sessions":len(dates)-slow,"Fast":fast,"Slow":slow,"One-way cost":f"{fee:.2%}"},
        chart=chart([t.isoformat() for t in dates[slow:]],**lines),
        tables=[table("Risk and return","Rule|Return|CAGR|Drawdown|Sharpe|Trades",summary),
                table("Indexed values","Session|Hold|Trend|Reversion",[[str(t)]+[round(float(a[i]),3) for a in lines.values()] for i,t in enumerate(dates[slow:])])])
