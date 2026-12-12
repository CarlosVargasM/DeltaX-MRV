"""Deterministic whole-field combination search, independently checked by exact LAEA union."""
import math
from shapely.geometry import shape,Point
from shapely.ops import transform,unary_union
from pyproj import CRS,Transformer

def subset(ranked,target,step):
    # Bounded subset-sum DP. Process fields in distance order; retain first route to each sum.
    goal=max(1,round(target/step))
    cap=goal+max(1,round(goal*.02))
    mask=(1<<(cap+1))-1
    reachable=1
    parents={}
    for i,(_,_,_,g) in enumerate(ranked):
        w=max(1,round(g.area/10000/step))
        if w>cap:continue
        new=((reachable<<w)&mask)&~reachable
        reachable|=new
        while new:
            low=new&-new;s=low.bit_length()-1
            parents[s]=(s-w,i)
            new^=low
        if (reachable>>goal)&1:break
    if not parents:return []
    s=min(parents,key=lambda v:(abs(v-goal),v>goal,v))
    inds=[]
    while s:
        s,i=parents[s];inds.append(i)
    return [ranked[i] for i in sorted(inds)]

def optimize(lat,lon,target,year,radii,tolerance,limit,lookup,baseline,other_ids,units=4000,passes=3):
    laea=CRS.from_proj4(f"+proj=laea +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m")
    aeqd=CRS.from_proj4(f"+proj=aeqd +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m")
    area_project=Transformer.from_crs("EPSG:4326",laea,always_xy=True).transform
    distance_project=Transformer.from_crs("EPSG:4326",aeqd,always_xy=True).transform
    origin=Point(0,0)
    def rank(f):
        g=shape(f["geometry"])
        return (transform(distance_project,g).distance(origin),str(f["id"]),f,transform(area_project,g))
    def measure(items):
        return unary_union([x[3] for x in items]).area/10000 if items else 0.0
    def score(items,area):
        err=abs(area-target)
        shared=sum(x[1] in other_ids for x in items)
        distance=sum(x[0] for x in items)/len(items)
        # Within 1%, prefer fewer previously assigned source IDs, then proximity and error.
        return (0,shared,distance,err) if err<=target*tolerance else (1,err,shared,distance)
    best=sorted([rank(f) for f in baseline["features"]],key=lambda x:(x[0],x[1]))
    best_area=measure(best);best_score=score(best,best_area) if best else (2,)
    best_radius=baseline["metadata"].get("selected_radius_km")
    improved=False;history=[]
    reason="radii_exhausted"
    for radius in radii:
        dy=radius/110;dx=radius/(110*math.cos(math.radians(lat)))
        data=lookup([lon-dx,lat-dy,lon+dx,lat+dy],year=year,limit=limit)
        if data["metadata"]["truncated"]:
            history.append({"radius_km":radius,"truncated":True,"retrieved":len(data["features"])})
            reason="query_truncated";break
        ranked=sorted((rank(f) for f in data["features"]),key=lambda x:(x[0],x[1]))
        ranked=[x for x in ranked if x[0]<=radius*1000 and x[3].is_valid and not x[3].is_empty]
        evaluated=0
        for pool in ([x for x in ranked if x[1] not in other_ids],ranked):
            desired=target
            seen=set()
            for _ in range(passes):
                items=subset(pool,desired,target/units)
                if not items:break
                ids=tuple(x[1] for x in items)
                if ids in seen:break
                seen.add(ids);evaluated+=1
                area=measure(items)
                s=score(items,area)
                if s<best_score:
                    best,best_area,best_score,best_radius=items,area,s,radius
                    improved=True
                if abs(area-target)<=target*tolerance:break
                # Compensate approximate summed area for measured overlap; never clip source polygons.
                desired+=target-area
                if desired<=0:break
            if best_score[0]==0 and best_score[1]==0:break
        history.append({"radius_km":radius,"truncated":False,"retrieved":len(data["features"]),
                        "within_radius":len(ranked),"combinations_validated":evaluated,
                        "best_area_ha":round(best_area,6),"best_shared_previous_ids":sum(x[1] in other_ids for x in best)})
        if best_score[0]==0:
            reason="within_tolerance";break
    if not improved:
        fc={"type":"FeatureCollection","features":baseline["features"],"metadata":dict(baseline["metadata"])}
    else:
        fields=[]
        for order,(distance,_,f,g) in enumerate(best,1):
            props=dict(f["properties"])
            props.update(distance_to_field_m=round(distance,1),computed_area_ha=round(g.area/10000,4),selection_order=order)
            props.pop("incremental_area_ha",None)
            fields.append({**f,"properties":props})
        fc={"type":"FeatureCollection","features":fields,"metadata":dict(baseline["metadata"])}
        fc["metadata"].update(selection_method="whole-field combinations; exact LAEA union; distance-ordered bounded subset sum",
            selected_count=len(fields),union_area_ha=round(best_area,4),difference_ha=round(best_area-target,4),
            selected_radius_km=best_radius,within_one_percent=abs(best_area-target)<=target*.01,
            within_tolerance=abs(best_area-target)<=target*tolerance,search_truncated=False)
    fc["metadata"].update(optimization_history=history,optimization_stop_reason=reason,
        optimization_improved=improved,optimization_shared_previous_ids=sum(x[1] in other_ids for x in best))
    return fc
