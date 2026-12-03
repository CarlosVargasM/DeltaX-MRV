"""Arithmetic execution of the SQL formula catalogue. No implicit model selection."""
import ast
import json
import math
import operator
import sqlite3
from functools import lru_cache
from parameters import initialize

OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Pow:operator.pow}
FUNCS={"exp":math.exp,"sqrt":math.sqrt,"ln":math.log}

@lru_cache(maxsize=1)
def registry():
    with sqlite3.connect(":memory:") as db:
        db.row_factory=sqlite3.Row
        initialize(db)
        return {r["code"]:dict(r) for r in db.execute(
            "SELECT e.*,c.formula,c.source_url FROM formula_execution e JOIN formula_catalog c USING(code)")}

def _number(x):
    return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)

def _eval(node,values):
    if isinstance(node,ast.Constant) and _number(node.value):
        return node.value
    if isinstance(node,ast.Name) and node.id in values:
        return values[node.id]
    if isinstance(node,ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_eval(node.left,values),_eval(node.right,values))
    if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.UAdd,ast.USub)):
        n=_eval(node.operand,values)
        return n if isinstance(node.op,ast.UAdd) else -n
    if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in FUNCS and len(node.args)==1 and not node.keywords:
        return FUNCS[node.func.id](_eval(node.args[0],values))
    raise ValueError("Unsupported SQL expression")

def calculate(code,values,*,reference=False):
    spec=registry()[code]
    if spec["execution_scope"]=="method_reference" and not reference:
        raise ValueError("Institutional reference is not an authorized own model")
    inputs=json.loads(spec["inputs_json"])
    missing=[k for k in inputs if not _number(values.get(k))]
    if missing:
        return {"code":code,"status":"no_data","value":None,"missing":missing}
    exp=spec["formula"]
    if spec["expression_mode"]=="assignment":
        lhs,exp=exp.split("=",1)
        if lhs.strip()!=spec["output_symbol"]:raise ValueError("SQL output mismatch")
    try:
        result=_eval(ast.parse(exp.replace("^","**"),mode="eval").body,{k:values[k] for k in inputs})
        if not _number(result):raise ValueError("Nonfinite or non-real result")
    except (ArithmeticError,ValueError,SyntaxError) as exc:
        raise ValueError("Formula processing error: "+code) from exc
    return {"code":code,"status":"calculated","value":float(result),"missing":[]}

def value(code,**inputs):
    return calculate(code,inputs)["value"]
