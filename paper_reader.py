"""Fixed program host shared by the synthetic checks and Orsu Python 3.8."""
import ast
import builtins
import collections
import csv
import datetime
import functools
import gzip
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import statistics
import struct
import sys
import time
import itertools

# Only a computational subset is exposed. Source code is reviewed separately by the owner.
NAMES = """abs all any bool dict divmod enumerate filter float int isinstance len list map max
min next range reversed round set sorted str sum tuple zip pow frozenset slice iter chr ord
ValueError TypeError IndexError KeyError ZeroDivisionError OverflowError Exception StopIteration""".split()
METHODS = set("""append add clear copy count discard extend get index insert items join keys
lower lstrip pop remove replace reverse rstrip setdefault sort split startswith endswith
strip upper update values union intersection difference issubset isdigit isalpha bit_length
year month day hour minute second weekday isoformat date total_seconds""".split())
MATH = set("""ceil floor sqrt exp expm1 log log1p log2 log10 sin cos tan asin acos atan2
degrees radians hypot pi e isfinite isinf isnan inf nan fsum factorial fabs trunc copysign erf""".split())
STATS = {"mean","median","pstdev","pvariance","stdev","variance","fmean"}
METHODS |= MATH | STATS
FEATURES = """Module FunctionDef arguments arg Return Assign AugAssign If For While Break
Continue Expr Pass Try ExceptHandler Raise Assert Lambda Load Store Del Delete Name Constant
BoolOp BinOp UnaryOp IfExp Dict Set List Tuple ListComp SetComp DictComp GeneratorExp
comprehension Compare Call keyword JoinedStr FormattedValue Attribute Subscript Starred
Slice Index ExtSlice Add Sub Mult Div FloorDiv Mod Pow LShift RShift BitOr BitAnd BitXor
And Or Not UAdd USub Invert Eq NotEq Lt LtE Gt GtE Is IsNot In NotIn""".split()


def validate(code):
    if not isinstance(code,str) or not 1<=len(code.encode())<=524288:
        raise ValueError("Program length")
    tree=ast.parse(code,feature_version=8)
    if not tree.body or any(not isinstance(node,ast.FunctionDef) for node in tree.body):
        raise ValueError("Only function definitions allowed")
    names=[f.name for f in tree.body]
    if names.count("analyze")!=1 or len(names)!=len(set(names)):
        raise ValueError("Expected distinct functions including analyze")
    for node in ast.walk(tree):
        if type(node).__name__ not in FEATURES:
            raise ValueError("Unsupported syntax "+type(node).__name__)
        if isinstance(node,ast.FunctionDef):
            a=node.args
            if (node.decorator_list or node.returns or a.defaults or a.kw_defaults
                    or a.kwonlyargs or a.posonlyargs or a.vararg or a.kwarg):
                raise ValueError("Use simple unannotated functions")
            if node.name=="analyze" and len(a.args)!=2:
                raise ValueError("Expected analyze(events, emit)")
        if isinstance(node,ast.arg) and node.annotation:
            raise ValueError("Annotations unavailable")
        if isinstance(node,ast.Attribute) and (node.attr not in METHODS or not isinstance(node.ctx,ast.Load)):
            raise ValueError("Unsupported attribute "+node.attr[:40])
        if isinstance(node,ast.Name) and node.id.startswith("__"):
            raise ValueError("Unsupported name")
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in {
            "exec","eval","open","compile","globals","locals","input","print","help","breakpoint",
            "vars","getattr","setattr","delattr","dir","type","super","memoryview","object"}:
            raise ValueError("Unavailable operation")
        if isinstance(node,ast.Constant) and not isinstance(node.value,(str,int,float,bool,type(None))):
            raise ValueError("Unsupported literal")
    return compile(tree,"analysis.py","exec",dont_inherit=True)


def functions(code,source=None):
    allowed={name:getattr(builtins,name) for name in NAMES}
    scope={"__builtins__":allowed,"math":math,"statistics":statistics,
           "Counter":collections.Counter,"defaultdict":collections.defaultdict,
           "deque":collections.deque,"utc":lambda t:datetime.datetime.fromtimestamp(t,datetime.timezone.utc)}
    exec(validate(code),scope)
    prefilter=scope.get("select_index")
    if prefilter and source!="therra-index":
        raise ValueError("select_index requires therra-index")
    return scope["analyze"],prefilter


def analyst(code):
    return functions(code)[0]


def selected_index(predicate,ordinal,meta):
    # Only an isolated copy of the metadata is visible to the approved predicate.
    include=predicate(ordinal,dict(footprint_ha=meta["footprint_ha"],occupied_h7=meta["occupied_h7"],
                                   source_counts=meta["source_counts"].copy()))
    if type(include) is not bool:raise ValueError("select_index must return bool")
    return include


def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1048576),b""):
            h.update(chunk)
    return h.hexdigest()


SUMMARY_FIELDS, SUMMARY_CHARS = 384, 24576
ROW_FIELDS, ROW_CHARS = 96, 8192


def compact(obj,limit):
    if limit==SUMMARY_CHARS:kind,bound="summary",SUMMARY_FIELDS
    elif limit==ROW_CHARS:kind,bound="emitted row",ROW_FIELDS
    else:raise ValueError("Invalid output budget")
    if type(obj) is not dict:
        raise ValueError(kind+" must be a flat dictionary")
    if not 1<=len(obj)<=bound:
        raise ValueError("%s has %d fields, expected 1 to %d"%(kind,len(obj),bound))
    for pos,(k,v) in enumerate(obj.items(),1):
        if not isinstance(k,str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,47}",k):
            raise ValueError("%s field %d needs an ASCII letter first and at most 48 letters, digits or underscores"%(kind,pos))
        if type(v) not in (int,float,bool,str,type(None)) or (isinstance(v,str) and len(v)>160):
            raise ValueError("%s field %d must be scalar, strings at most 160 characters"%(kind,pos))
        if type(v) is float and not math.isfinite(v):
            raise ValueError("%s field %d is not finite, use None for missing estimates"%(kind,pos))
    s=json.dumps(obj,allow_nan=False,separators=(",",":"),sort_keys=True)
    if len(s)>limit:
        raise ValueError("%s uses %d JSON characters, maximum %d"%(kind,len(s),limit))
    return s


def observation(raw,atlas):
    cell,tix=struct.unpack_from(">QQ",raw)
    power,conf,sensor=struct.unpack_from("<fBB",raw,16)
    flags=struct.unpack_from(">H",raw,22)[0]
    level=tix>>42
    if not 1<=level<=40 or (sensor==65)!=atlas:
        raise ValueError("Record mismatch")
    ts=(((tix & ((1<<42)-1))>>(42-level))<<(40-level))-(1<<39)
    return (ts,chr(sensor),None if atlas or not math.isfinite(power) else power,
            "%015x"%cell,None if atlas else conf,flags,level)


def header(f):
    b=f.read(28)
    if len(b)!=28 or b[:4]!=b"FRP1" or b[24:]!=b"NONE":
        raise ValueError("Invalid FRP1 framing")


def read_exact(f,n):
    buf=f.read(n)
    if len(buf)!=n:
        raise ValueError("Truncated input")
    return buf


def member(f,size,count,atlas):
    if size>512*1024**2 or count>50000000:
        raise ValueError("Member exceeds supported size")
    # Keep one compressed member in memory. Decode observations lazily.
    raw=read_exact(f,size)
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as z:
        header(z)
        while count:
            take=min(8192,count)
            block=read_exact(z,24*take)
            for i in range(0,len(block),24):
                yield observation(block[i:i+24],atlas)
            count-=take
        if z.read(1):
            raise ValueError("Incorrect member count")


def archive(sel,log,prefilter=None):
    root=Path(sel["root"])
    idx=root/"H3TI/ARCHIVE.index16.bin"
    manifest=json.loads((root/"PRODUCT_COMPLETE.json").read_text())
    if (str(root.resolve())!=sel["release"] or manifest["events"]!=sel["rows"]
            or manifest["index16Sha256"]!=sel["digest"] or sha(idx)!=sel["digest"]):
        raise ValueError("Release changed")
    log["index_sha256"]=sel["digest"]
    rich=None
    if sel["source"]=="therra-index":
        path=Path(sel["index_file"])
        if path.is_symlink() or path.stat().st_size!=256*(sel["rows"]+1):raise ValueError("Index256 length")
        if prefilter:log.update(index_candidates=0,index_skipped=0)
        rich=path.open("rb")
        base_hash=hashlib.sha256()
        rows_hash=hashlib.sha256()
    handles=collections.OrderedDict()
    try:
        if rich:
            h=read_exact(rich,256)
            if (struct.unpack_from("<8sHHQI",h)!=(b"H3IX256"+bytes(1),1,256,sel["rows"],256) or
                    struct.unpack_from("<QQ",h,28)!=(sel["rows"],0)):raise ValueError("Index256 header")
        with idx.open("rb") as f:
            magic,version,width,total=struct.unpack("<8sHHI",read_exact(f,16))
            if ((magic,version,width,total)!=(b"H3IX16\0\0",1,16,sel["rows"])
                    or idx.stat().st_size!=16+16*total):
                raise ValueError("Invalid index16")
            # No first-date pruning. Earlier starts may have members inside the window.
            for i in range(total):
                raw=read_exact(f,16)
                w,prefix,h7,_,_,offset=struct.unpack("<IIHBBI",raw)
                if rich:
                    rec=read_exact(rich,256)
                    if rec[:16]!=raw:raise ValueError("Index256 identity mismatch at row "+str(i))
                    base_hash.update(raw)
                    rows_hash.update(rec)
                log["index_rows"]+=1
                base=(w>>21)&127
                first=(32<<42)|(prefix<<10)
                lower=prefix*256-(1<<39)
                if base>121 or offset<64:
                    raise ValueError("Bad index entry")
                if lower>=sel["end"]:
                    continue
                # The two-bin temporal cover conservatively includes all member times.
                k=w>>28
                upper=((prefix>>k)+2)*(256<<k)-(1<<39)
                if upper<=sel["start"]:
                    continue
                if rich:
                    area=struct.unpack_from("<f",rec,41)[0]
                    meta=dict(footprint_ha=area if math.isfinite(area) and area>=0 else None,
                              occupied_h7=h7 if h7<65535 else None,
                              source_counts={name:struct.unpack_from("<I",rec,103+12*k)[0] for k,name in enumerate("MS12EWHF")})
                    if prefilter:
                        log["index_candidates"]+=1
                        if not selected_index(prefilter,i,meta):
                            log["index_skipped"]+=1
                            continue
                anchor=(1<<59)|(7<<52)|(base<<45)|((w&0x1fffff)<<24)|0xffffff
                h0=(1<<59)|(base<<45)|((1<<45)-1)
                year=datetime.datetime.fromtimestamp(lower,datetime.timezone.utc).year
                path=root/"ARCHIVE"/str(year)/("%015x.h3tixarchz"%h0)
                if path not in handles:
                    if len(handles)>=96:
                        handles.popitem(last=False)[1].close()
                    handles[path]=path.open("rb")
                stream=handles[path]
                handles.move_to_end(path)
                stream.seek(offset-64)
                tag,_,v,a,t,last,n,_,length=struct.unpack("<8sIIQQQQdQ",read_exact(stream,64))
                if (tag,v,a,t)!=(b"H3TARC1\0",1,anchor,first) or not n or not length:
                    raise ValueError("Invalid archive envelope")
                recs=member(stream,length,n,sel["source"]=="atlas")
                key="%015x_%012x"%(a,t)
                if rich:
                    meta["hotspots"]=n
                    yield (key,meta),recs
                else:yield key,recs
            if rich:
                stamp={"source":base_hash.hexdigest(),"rows":rows_hash.hexdigest()}
                if rich.read(1) or stamp!=sel["index_pin"]:raise ValueError("Index256 checksum mismatch")
                log["index256"]=stamp
    finally:
        if rich:rich.close()
        for f in handles.values():
            f.close()


def single_file(sel,log):
    path=Path(sel["file"])
    if path.is_symlink() or not path.is_file():
        raise ValueError("Missing or linked input")
    st=path.stat()
    if sel["source"]=="snpp-pilot":
        if sha(path)!=sel["digest"]:
            raise ValueError("Pinned CSV changed")
        log["csv_sha256"]=sel["digest"]
        with path.open(encoding="utf-8-sig",newline="") as f:
            for i,r in enumerate(csv.DictReader(f)):
                t=r["acq_time"].strip().zfill(4)
                d=datetime.datetime.strptime(r["acq_date"]+t,"%Y-%m-%d%H%M")
                ts=int((d-datetime.datetime(1970,1,1)).total_seconds())
                if sel["start"]<=ts<sel["end"]:
                    yield str(i),iter((r,))
    else:
        with path.open("rb") as f:
            header(f)
            if (st.st_size-28)%24:
                raise ValueError("Truncated file")
            for i in range(0,(st.st_size-28)//24,4096):
                data=f.read(24*4096)
                yield str(i),(observation(data[j:j+24],False) for j in range(0,len(data),24))
    sf=path.stat()
    if (st.st_size,st.st_mtime_ns,st.st_ino)!=(sf.st_size,sf.st_mtime_ns,sf.st_ino):
        raise ValueError("Input changed during read")
    log["input_size"]=st.st_size


def events(sel,log,prefilter=None):
    if sel["source"]=="numerical":
        log.update(groups=1,observations_seen=1,records=1)
        yield "scenario",iter([dict(sel["parameters"])])
        return
    groups=archive(sel,log,prefilter) if sel["source"] in ("therra","therra-index","atlas") else single_file(sel,log)
    for key,rows in groups:
        def selected():
            for r in rows:
                log["observations_seen"]+=1
                if sel["source"]!="snpp-pilot" and not sel["start"]<=r[0]<sel["end"]:
                    continue
                log["records"]+=1
                yield r
        seq=selected()
        first=next(seq,None)
        if first is None:
            continue
        log["groups"]+=1
        stream=itertools.chain((first,),seq)
        yield key,stream
        # Always verify the member, even if the algorithm skipped some detections.
        collections.deque(stream,maxlen=0)


def run(code,sel):
    log=dict(index_rows=0,groups=0,observations_seen=0,records=0,emitted=0)
    fn,prefilter=functions(code,sel["source"])
    seq=events(sel,log,prefilter)
    with gzip.open("rows.jsonl.gz","xt",encoding="utf8",compresslevel=2) as table:
        def emit(obj):
            line=compact(obj,ROW_CHARS)
            if "columns" not in log:log["columns"]=list(obj)
            log["output_bytes"]=log.get("output_bytes",0)+len(line)+1
            if log["output_bytes"]>1024**3:
                raise ValueError("Table exceeds 1 GiB")
            table.write(line+"\n")
            log["emitted"]+=1
        summary=fn(seq,emit)
        if next(seq,None) is not None:
            raise ValueError("Partial scan")
        compact(summary,SUMMARY_CHARS)
    log["compressed_bytes"]=Path("rows.jsonl.gz").stat().st_size
    return dict(summary=summary,audit=log,table_sha256=sha("rows.jsonl.gz"))


def scene(data):
    limits={"title":54,"caption":124,"label":44,"left":23,"right":23,"value":14}
    if type(data) is not dict or set(data)-set(limits)-{"seconds","values"}:
        raise ValueError("Invalid scene")
    out={}
    for key,n in limits.items():
        v=data.get(key,"")
        if type(v) is not str or len(v)>n or not v.isprintable():
            raise ValueError("Invalid scene text")
        out[key]=v
    values=data.get("values",[])
    if (type(values) is not list or len(values)>80 or
        any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>1e18 for x in values)):
        raise ValueError("Invalid chart")
    seconds=data.get("seconds",6)
    if not out["title"] or type(seconds) is not int or not 2<=seconds<=20:
        raise ValueError("Invalid duration or title")
    if values and (not out["label"] or not out["left"] or not out["right"]):
        raise ValueError("A chart requires labels")
    return dict(out,values=values,seconds=seconds)


def local_rows(file):
    path=Path(file)
    read=gzip.open if path.suffix==".gz" else open
    with read(path,"rt",encoding="utf-8-sig",newline="") as stream:
        if path.name.endswith((".csv",".csv.gz")):
            yield from csv.DictReader(stream)
        elif path.name.endswith(".json"):
            obj=json.load(stream)
            yield from (obj if type(obj) is list else [obj])
        else:
            for line in stream:
                if line.strip():
                    yield json.loads(line)


def local_job(req):
    # The sandbox can read exactly one approved input. The output path is fixed.
    video=req["source"]=="video"
    count=0
    size=0
    with gzip.open(req["output"],"wt",encoding="utf8",compresslevel=2) as f:
        def emit(obj):
            nonlocal count,size
            line=json.dumps(scene(obj),allow_nan=False) if video else compact(obj,ROW_CHARS)
            size+=len(line)+1
            count+=1
            if (video and count>120) or size>1024**3:
                raise ValueError("Output cap")
            f.write(line+"\n")
        seen=0
        def events():
            nonlocal seen
            for i,row in enumerate(local_rows(req["file"])):
                if not isinstance(row,dict):raise ValueError("Expected objects")
                seen+=1
                yield str(i),iter((row,))
        it=events()
        summary=analyst(req["code"])(it,emit)
        if next(it,None) is not None or (video and not count):
            raise ValueError("Incomplete computation")
        compact(summary,SUMMARY_CHARS)
    return dict(summary=summary,audit=dict(records=seen,groups=seen,index_rows=0,emitted=count))


def smoke_detail(exc,case):
    # Never relay arbitrary exception text, real records, program source or paths.
    tb=exc.__traceback__
    number=0
    frame=""
    while tb:
        frame=tb.tb_frame.f_code
        if tb.tb_frame.f_code.co_filename=="analysis.py":number=tb.tb_lineno
        tb=tb.tb_next
    message=type(exc).__name__
    if frame is compact.__code__ and type(exc) is ValueError:
        message=str(exc)[:155]
    elif str(exc)=="Partial synthetic scan":message="consume all event groups even when no eligible pairs exist"
    elif type(exc) is ValueError:
        message={"min() iterable argument is empty":"guard min on an empty set",
                 "max() iterable argument is empty":"guard max on an empty set","math domain error":"check the domains of logs and roots","min() arg is an empty sequence":"guard min on an empty set",
                 "max() arg is an empty sequence":"guard max on an empty set"}.get(str(exc),"check empty groups, numeric domains and unpacking")
    elif isinstance(exc,ZeroDivisionError):message="guard zero denominators and use None when undefined"
    elif isinstance(exc,NameError) and getattr(exc,"name",None):message="name unavailable in program host"
    elif isinstance(exc,KeyError):message="missing key, check initialization and schema"
    elif isinstance(exc,TypeError):message="check types, missing values and iterator use"
    return dict(case=case,error=type(exc).__name__,line=number,problem=message)


def smoke(code,source,fields=()):
    # No real observations or network. A smoke check is not scientific validation.
    import resource
    resource.setrlimit(resource.RLIMIT_CPU,(4,4))
    resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
    fn,prefilter=functions(code,source)
    rows=[(1754390528,s,p,"8928308280fffff",127,0,32) for s,p in
          [("S",2.),("F",3.),("S",0.),("1",4.),("H",None),("2",7.),("W",4.),("E",6.)]]
    if source=="atlas":
        rows=[(r[0],"A",None,r[3],None,0,32) for r in rows[:2]]
    if source=="snpp-pilot":
        rows=[dict(acq_date="2025-08-05",acq_time="1030",latitude="40",longitude="8",frp="2",
                   daynight="D",confidence="n",satellite="N",type="0",scan="1",track="1")]
    if source in ("local","video"):
        rows=[{k:1.0 for k in fields}]
    # Only the synthetic check collects both shape errors. Real output always fails closed.
    def check(obj):
        if source=="video":scene(obj)
        elif not row_error:
            try:compact(obj,ROW_CHARS)
            except ValueError as exc:
                caller=sys._getframe(1)
                row_error.append((str(exc),caller.f_lineno if caller.f_code.co_filename=="analysis.py" else 0))
    for groups in [[],[("fixture-1",iter(rows)),("fixture-2",iter(rows[:1]))]]:
        if source=="therra-index":
            groups=[((key,dict(footprint_ha=11000. if i==0 else None,hotspots=len(rows) if i==0 else 1,
                         occupied_h7=1,source_counts={x:1 for x in "MS12EWHF"})),g) for i,(key,g) in enumerate(groups)]
        # Exercise the metadata contract independently. Always test analyze on populated data.
        if prefilter:
            for i,((key,meta),_) in enumerate(groups):
                try:selected_index(prefilter,i,meta)
                except Exception as exc:
                    detail=smoke_detail(exc,"nonempty fixture")
                    if not detail["line"]:detail["problem"]="select_index must take ordinal and metadata and return bool"
                    exc.fixture_detail=detail
                    raise
        it=iter(groups)
        row_error=[]
        try:
            summary=fn(it,check)
            compact(summary,SUMMARY_CHARS)
            if row_error:raise ValueError("Invalid synthetic row")
            if source not in ("video","local") and any(type(x) is str for x in summary.values()):
                raise ValueError("String summary")
            if next(it,None) is not None:
                raise ValueError("Partial synthetic scan")
        except Exception as exc:
            detail=smoke_detail(exc,"nonempty fixture" if groups else "empty fixture")
            if str(exc)=="String summary":detail["problem"]="use numbers, bool or None for summary values"
            if row_error:
                message,number=row_error[0]
                if str(exc)!="Invalid synthetic row":message+=". "+detail["problem"]
                detail.update(problem=message[:240],line=number)
            exc.fixture_detail=detail
            raise



def compact(obj,limit):
    s=json.dumps(obj,allow_nan=False,separators=(",",":"))
    if len(s)>4000000:raise ValueError("Individual JSON output exceeds 4 MB")
    return s

if __name__=="__main__":
    config=json.loads(Path("input.json").read_text())
    out=run(Path("analysis.py").read_text(),config["selection"])
    out.update(job=os.environ["SLURM_JOB_ID"],code_sha256=config["code_sha256"],id=config["id"])
    payload=json.dumps(out,allow_nan=False)
    if len(payload)>7500000:raise ValueError("Use emit for the detailed table")
    Path("done.tmp").write_text(payload)
    os.replace("done.tmp","done.json")
