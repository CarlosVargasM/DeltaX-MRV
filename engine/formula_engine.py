"""Read and execute the SQL catalogue safely; reference calculations are not operational model selection."""
import ast,json,math,operator,sqlite3
from functools import lru_cache
from parameters import initialize

OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Pow:operator.pow}
def _number(x):
    return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def _vector(x):
    return isinstance(x,(list,tuple))
def _valid(x):
    return _number(x) or (_vector(x) and len(x)>0 and all(_number(v) for v in x))
def _binary(op,a,b):
    if _vector(a) and _vector(b):
        if len(a)!=len(b):raise ValueError("Vector length mismatch")
        return [_binary(op,x,y) for x,y in zip(a,b)]
    if _vector(a):return [_binary(op,x,b) for x in a]
    if _vector(b):return [_binary(op,a,y) for y in b]
    v=op(a,b)
    if not _number(v):raise ValueError("Invalid mathematical domain")
    return v
def _unary(fn,a):
    if _vector(a):return [_unary(fn,x) for x in a]
    v=fn(a)
    if not _number(v):raise ValueError("Invalid mathematical domain")
    return v
def _t_quantile(p,dof):
    from scipy.stats import t
    if not (0<p<1 and dof>0):raise ValueError("Invalid t quantile")
    return float(t.ppf(p,dof))

@lru_cache(maxsize=1)
def registry():
    with sqlite3.connect(":memory:") as db:
        db.row_factory=sqlite3.Row
        initialize(db)
        rows={r["code"]:dict(r) for r in db.execute("SELECT e.*,c.formula,c.source_url FROM formula_execution e JOIN formula_catalog c USING(code)")}
        for r in rows.values():r["vector_inputs"]=[];r["fixed"]={}
        for r in db.execute("SELECT * FROM formula_vector_inputs"):
            rows[r["code"]]["vector_inputs"]=json.loads(r["symbols_json"])
        # Only named constants needed by the registered expression. Numeric literals remain in SQL.
        for r in db.execute("SELECT code,symbol,fixed_value FROM formula_variables WHERE role='constante' AND fixed_value IS NOT NULL"):
            if r["code"] in rows and r["symbol"].isidentifier():
                rows[r["code"]]["fixed"][r["symbol"]]=r["fixed_value"]
        return rows

def _eval(node,values):
    if isinstance(node,ast.Constant) and _number(node.value):return node.value
    if isinstance(node,ast.Name) and node.id in values:return values[node.id]
    if isinstance(node,ast.BinOp) and type(node.op) in OPS:return _binary(OPS[type(node.op)],_eval(node.left,values),_eval(node.right,values))
    if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.UAdd,ast.USub)):
        return _unary(operator.neg if isinstance(node.op,ast.USub) else operator.pos,_eval(node.operand,values))
    if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and not node.keywords:
        fn=node.func.id
        a=[_eval(x,values) for x in node.args]
        if fn in ("exp","sqrt","ln") and len(a)==1:return _unary({"exp":math.exp,"sqrt":math.sqrt,"ln":math.log}[fn],a[0])
        if fn in ("SUM","max") and len(a)==1 and _vector(a[0]) and a[0]:return math.fsum(a[0]) if fn=="SUM" else max(a[0])
        if fn=="clip" and len(a)==3 and a[1]<=a[2]:return _unary(lambda x:max(a[1],min(x,a[2])),a[0])
        if fn=="t" and len(a)==2:return _t_quantile(*a)
    raise ValueError("Unsupported SQL expression")
@lru_cache(maxsize=256)
def _compile(expr):
    return ast.parse(expr.replace("^","**"),mode="eval").body

def calculate(code,values,*,reference=False):
    spec=registry()[code]
    if spec["execution_scope"]=="method_reference" and not reference:
        raise ValueError("Institutional reference is not an authorized own model")
    required=json.loads(spec["inputs_json"])
    # Named constants are SQL-owned, not caller overrides.
    bound={k:values.get(k) for k in required}
    bound.update(spec["fixed"])
    missing=[k for k in required if not _valid(bound.get(k))]
    if missing:return {"code":code,"status":"no_data","value":None,"missing":missing}
    for k in required:
        if (k in spec["vector_inputs"])!=_vector(bound[k]):
            raise ValueError("Input shape mismatch: "+code+"/"+k)
    vector_lengths={len(bound[k]) for k in spec["vector_inputs"]}
    if len(vector_lengths)>1:raise ValueError("Unaligned vectors: "+code)
    # Negative observed spectral indicators never enter an operational or reference calculation.
    spectral={"NDVI","EVI","SAVI","NDRE","NDMI","NBR","MSAVI","NBR2"}
    excluded=[k for k in required if (k in spectral or k.split("_")[0] in spectral) and _number(bound[k]) and bound[k]<0]
    if excluded:return {"code":code,"status":"excluded_negative","value":None,"missing":excluded}
    exp=spec["formula"]
    if spec["expression_mode"]=="assignment":
        lhs,exp=exp.split("=",1)
        if lhs.strip()!=spec["output_symbol"]:raise ValueError("SQL output mismatch")
    try:
        if "+/-" in exp:
            center,width=exp.split("+/-",1)
            x=_eval(_compile(center.strip()),bound);w=_eval(_compile(width.strip()),bound)
            if w<0:raise ValueError("Negative interval width")
            result=[x-w,x+w]
        else:result=_eval(_compile(exp.strip()),bound)
        if not _valid(result):raise ValueError("Nonfinite or non-real result")
        if _vector(result) and code!="GEDI-07":raise ValueError("Unexpected vector output")
    except (ArithmeticError,ValueError,SyntaxError,TypeError) as exc:
        raise ValueError("Formula processing error: "+code) from exc
    if code in spectral and result<0:return {"code":code,"status":"excluded_negative","value":None,"missing":[]}
    return {"code":code,"status":"calculated","value":result,"missing":[]}

def value(code,**inputs):return calculate(code,inputs)["value"]
