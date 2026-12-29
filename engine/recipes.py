"""Local, public recipe data and transparent market value estimates."""
# SPDX-License-Identifier: GPL-3.0-only
from dataclasses import dataclass
from pathlib import Path
import gzip, json, unicodedata, functools

@dataclass(frozen=True)
class Recipe:
    id:int; job:int; level:int; result:int; quantity:int; hq:bool; ingredients:tuple

def normalized(s):
    return "".join(c for c in unicodedata.normalize("NFKD",s.casefold()) if not unicodedata.combining(c))

class Catalog:
    def __init__(self,path=None):
        self.names={};self.untradeable=set();self.recipes={};self.by_job={}
        try:
            with gzip.open(path or Path(__file__).with_name("recipes.json.gz"),"rt",encoding="utf-8") as f:data=json.load(f)
            self.names=data["names"];self.untradeable=set(data["untradeable"])
            for i,j,l,r,q,h,m in data["recipes"]:
                row=Recipe(i,j,l,r,q,h,tuple(tuple(x) for x in m));self.recipes[i]=row;self.by_job.setdefault(j,[]).append(row)
        except (OSError,ValueError,TypeError,KeyError):self.recipes={};self.by_job={}
    def name(self,item,lang):
        return self.names.get(lang,{}).get(str(item)) or self.names.get("en",{}).get(str(item)) or f"Item #{item}"
    @functools.lru_cache(maxsize=32)
    def find(self,job,lang,query=""):
        query=normalized(query.strip())
        rows=self.by_job.get(job,[])
        return sorted((r for r in rows if not query or query in normalized(self.name(r.result,lang))),key=lambda r:(r.level,normalized(self.name(r.result,lang)),r.id))

class ResourceCatalog(Catalog):
    def __init__(self,path=None):
        self.names={};self.untradeable=set();self.recipes={};self.by_job={}
        try:
            with gzip.open(path or Path(__file__).with_name("gatherables.json.gz"),"rt",encoding="utf-8") as f:data=json.load(f)
            self.names=data["names"];self.untradeable=set(data["untradeable"])
            for j,item,level in data["resources"]:
                ident=j*500000+item
                row=Recipe(ident,j,level,item,1,False,());self.recipes[ident]=row;self.by_job.setdefault(j,[]).append(row)
        except (OSError,ValueError,TypeError,KeyError):self.recipes={};self.by_job={}

def level_groups(rows):
    groups={}
    for r in rows:
        start=((r.level-1)//10)*10+1 if r.level>0 else 0
        groups.setdefault(start,[]).append(r)
    return sorted(groups.items())

def accordion_rows(rows,expanded):
    out=[]
    for start,items in level_groups(rows):
        out.append(("group",start,len(items)))
        if start in expanded:out.extend(("recipe",r.id,r) for r in items)
    return out

def value(recipe,prices,result_quality="NQ"):
    """One craft, NQ components, output quantity accounted for; no missing quote is zero."""
    parts=[prices.get((item,"NQ")) for item,q in recipe.ingredients]
    cost=sum(p*q for p,(_,q) in zip(parts,recipe.ingredients)) if all(p is not None for p in parts) else None
    result=prices.get((recipe.result,result_quality))
    revenue=result*recipe.quantity if result is not None else None
    margin=revenue-cost if revenue is not None and cost is not None else None
    return cost,revenue,margin
