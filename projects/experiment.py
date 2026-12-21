"""Two independent binary arms with fixed-horizon inference and planning."""
from math import ceil, sqrt
import numpy as np
from scipy.stats import norm, binomtest, fisher_exact
from .common import require, number, report, table


def wilson(p, n, z):
    scale = 1 + z*z/n
    center = (p + z*z/(2*n))/scale
    radius = z*sqrt(p*(1-p)/n + z*z/(4*n*n))/scale
    return center-radius, center+radius


def run(d):
    a, b = [number(d[k], 1, 10000000, True) for k in ('visits_a', 'visits_b')]
    x, y = number(d['wins_a'], 0, a, True), number(d['wins_b'], 0, b, True)
    p, q = x/a, y/b
    z = norm.ppf(.975)
    left, right = wilson(p, a, z), wilson(q, b, z)
    delta = q-p
    lo = delta-sqrt((q-right[0])**2+(left[1]-p)**2)
    hi = delta+sqrt((right[1]-q)**2+(p-left[0])**2)
    pooled = (x+y)/(a+b)
    se = sqrt(pooled*(1-pooled)*(1/a+1/b))
    sparse = min(a,b)*min(pooled,1-pooled) < 5
    pv = fisher_exact([[x,a-x],[y,b-y]]).pvalue if sparse else 2*norm.sf(abs(delta)/se)
    mismatch = binomtest(a, a+b, .5).pvalue
    rng = np.random.default_rng(2026)
    draws = rng.beta(y+1,b-y+1,50000) - rng.beta(x+1,a-x+1,50000)
    mde = number(d['mde'], .01, 99)/100
    require(p + mde < 1, "Choose a planning lift that keeps A plus the lift below 100%.")
    mid = p + mde/2
    size = ceil(((z*sqrt(2*mid*(1-mid))+norm.ppf(.8)*sqrt(p*(1-p)+(p+mde)*(1-p-mde)))/mde)**2)
    title = "No clear winner"
    if pv < .05 and lo*hi > 0:
        title = "B converts better" if delta > 0 else "A converts better"
    if mismatch < .001:
        title = "Check traffic allocation before deciding"
    return report(title, "Assumes independent visitors, a 50/50 split and one fixed endpoint. The interval uses Wilson bounds. Bayesian estimates use uniform priors and 50,000 draws.",
        {"Difference":f"{100*delta:+.2f} pp","95% interval":f"{100*lo:.2f} to {100*hi:.2f} pp",
         "Two-sided p":f"{pv:.4g}","P(B beats A)":f"{(draws>0).mean():.2%}"},
        tables=[table("Observed conversion","Arm|Visitors|Converted|Rate",[["A",a,x,f"{p:.3%}"],["B",b,y,f"{q:.3%}"]]),
                table("Design checks","Measure|Result",[
                    ["Test", "Fisher exact" if sparse else "Two-proportion z"],
                    ["Allocation p-value",f"{mismatch:.4g}"],["Relative change",f"{delta/p:+.2%}" if p else "Undefined"],
                    ["Estimated visitors per arm for 80% power",f"{size:,}"]])])
