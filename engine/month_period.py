"""Months of a period. By default, the last 60 complete months."""
import argparse,json
from datetime import date

def shift(month,n):
    y,m=map(int,month.split("-"));k=y*12+m-1+n
    return f"{k//12}-{k%12+1:02d}"

def months(start=None,end=None,today=None):
    current=(today or date.today()).strftime("%Y-%m")
    end=end or shift(current,-1);start=start or shift(end,-59)
    if not start<=end<=current:raise ValueError("Invalid period: "+start+" to "+end)
    out=[start]
    while out[-1]<end:out.append(shift(out[-1],1))
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--start");p.add_argument("--end");a=p.parse_args()
    print(json.dumps(months(a.start,a.end)))
