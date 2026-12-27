"""Months of a period. By default, the last 60 complete months.

A month ends by default on day 6 of the next one, as in territorial-stock.yml of DeltaX-EarthEngine:
its last scenes are published days later, and a published month is not calculated again.
"""
import argparse,json
from datetime import date

SETTLED_DAY=6

def shift(month,n):
    y,m=map(int,month.split("-"));k=y*12+m-1+n
    return f"{k//12}-{k%12+1:02d}"

def months(start=None,end=None,today=None):
    today=today or date.today();current=today.strftime("%Y-%m")
    end=end or shift(current,-1 if today.day>=SETTLED_DAY else -2);start=start or shift(end,-59)
    if not start<=end<=current:raise ValueError("Invalid period: "+start+" to "+end)
    out=[start]
    while out[-1]<end:out.append(shift(out[-1],1))
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--start");p.add_argument("--end");a=p.parse_args()
    print(json.dumps(months(a.start,a.end)))
