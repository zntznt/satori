"""Independent contract model. None assessment means no committed record."""
import json,re
PRE=dict.fromkeys('files config peers channels binary'.split(),'host')|dict.fromkeys('login route quota included'.split(),'account')
POST=dict.fromkeys(['reaped','clean'],'observer')
ALL=list(PRE)+['protocol']+list(POST)
U,S,C='unknown','satisfied','contradicted'
def stage(raw,required,binding,t):
    def unique(pairs):
        assert len(dict(pairs))==len(pairs)
        return dict(pairs)
    assert len(raw)<=8192
    obj=json.loads(raw.decode('utf8'),object_pairs_hook=unique)
    assert set(obj)=={'binding','attempt','until','facts'} and obj['attempt']=='p1' and obj['binding']==binding
    assert type(obj['until']) is int
    facts=obj['facts']
    assert type(facts)==list and len(facts)<=32
    votes={k:set() for k in required}
    for f in facts:
        assert set(f)=={'key','source','ok'} and type(f['ok']) is bool
        k=f['key']
        assert re.fullmatch('[a-z0-9]{1,32}',f['source'])
        if f['source']==required[k]:votes[k].add(f['ok'])
    return {k:'stale' if t>=obj['until'] else 'conflict' if len(v)>1 else S if True in v else C if False in v else U for k,v in votes.items()}
def expected(pre,post,binding,t,wire=S):
    out=dict.fromkeys(ALL,U)
    try:out.update(stage(pre,PRE,binding,t))
    except Exception:return None,False,False
    started=all(out[k]==S for k in PRE)
    if started:
        if wire=='invalid':return None,True,True
        out['protocol']=wire
        try:out.update(stage(post,POST,binding,t))
        except Exception:return None,True,True
    a='rejected' if C in out.values() else 'qualified' if set(out.values())=={S} else 'inconclusive'
    return dict(assessment=a,findings=out,authority='none',started=started),started,True
