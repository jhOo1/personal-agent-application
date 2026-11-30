"""A bounded product of task decisions with source-backed forbidden subassignments."""
from itertools import product
from math import prod


def validate(table, sources):
    """Check the finite interface and verbatim provenance before solving."""
    if table == {"mode":"DIRECT"}:
        return None
    if not isinstance(table, dict) or set(table) != {"dimensions","clauses"}:
        raise ValueError("Unexpected table schema")
    dimensions, clauses = table["dimensions"],table["clauses"]
    if not isinstance(dimensions,list) or not 2 <= len(dimensions) <= 4:
        raise ValueError("Expected two to four linked decisions")
    names = []
    for dim in dimensions:
        if not isinstance(dim,dict) or set(dim) != {"decision","values"}:
            raise ValueError("Unexpected dimension schema")
        name, values = dim["decision"],dim["values"]
        if not isinstance(name,str) or not name.strip() or len(name)>180:
            raise ValueError("Invalid decision")
        if (not isinstance(values,list) or not 2<=len(values)<=4
                or any(not isinstance(v,str) or not v.strip() or len(v)>280 for v in values)
                or len(set(values))!=len(values)):
            raise ValueError("Invalid option classes")
        names.append(name)
    if len(set(names))!=len(names):
        raise ValueError("Repeated decision")
    if not isinstance(clauses,list) or not 1<=len(clauses)<=10:
        raise ValueError("Missing restrictions")
    forbidden = set()
    for clause in clauses:
        if not isinstance(clause,dict) or set(clause)!={"source","quote","reject"}:
            raise ValueError("Unexpected restriction schema")
        key, quote, reject = (clause[k] for k in ("source","quote","reject"))
        if not isinstance(key,str) or key not in sources:
            raise ValueError("Source is outside the visible evidence")
        if not isinstance(quote,str) or not 8<=len(quote)<=320 or quote not in sources[key]:
            raise ValueError("Restriction lacks an exact evidence excerpt")
        if not isinstance(reject,list) or not 1<=len(reject)<=len(dimensions):
            raise ValueError("Invalid forbidden subassignment")
        keys = set()
        pairs = []
        for entry in reject:
            if not isinstance(entry,list) or len(entry)!=2:
                raise ValueError("Restriction must specify a decision and a value")
            dim,value = entry
            if (type(dim) is not int or not 0<=dim<len(dimensions) or dim in keys
                    or type(value) is not int or not 0<=value<len(dimensions[dim]["values"])):
                raise ValueError("Restriction has an invalid coordinate")
            keys.add(dim)
            pairs.append((dim,value))
        forbidden.add(tuple(sorted(pairs)))
    return dimensions,forbidden


def solve(table, sources):
    checked = validate(table,sources)
    if checked is None:
        return {"status":"DIRECT"}
    dimensions, forbidden = checked
    domains = [range(len(d["values"])) for d in dimensions]
    feasible = [x for x in product(*domains)
                if not any(all(x[d]==v for d,v in clause) for clause in forbidden)]
    if not feasible:
        return {"status":"UNSAT","universe":prod(map(len,domains)),"feasible":0}
    projection = prod(len(set(column)) for column in zip(*feasible,strict=True))
    # When the product matches, filtering the choices independently gives exactly the same plans.
    status = "COUPLED" if len(feasible)<projection else "SEPARABLE"
    report = {"status":status,"universe":prod(map(len,domains)),"projected":projection,"feasible":len(feasible)}
    if status=="COUPLED":
        report["solutions"] = [list(x) for x in feasible]
    return report
