"""Measure direct and real loopback HTTP overhead on the frozen synthetic bank."""
import argparse
import json
import math
import platform
from pathlib import Path
import statistics
import tempfile
import threading
import time
from urllib.request import ProxyHandler, Request, build_opener
from tutor.r32 import solve
from tutor.server import Server,API

ROOT=Path(__file__).resolve().parent


def stats(values):
    ordered=sorted(values)
    return {'samples':len(ordered),'p50_ms':round(statistics.median(ordered),4),
            'p95_ms':round(ordered[math.ceil(.95*len(ordered))-1],4),
            'max_ms':round(ordered[-1],4)}


def run(repetitions=5):
    old=json.loads((ROOT/'benchmark/QUESTION-BANK.json').read_text())
    new=json.loads((ROOT/'qualification/NOVEL-BANK.json').read_text())
    inputs=[({k:c[k] for k in ('language','topic','question')},c.get('expected_route','deterministic'),'novel' if c['id'].startswith('r32-') else 'regression') for c in old+new]
    direct=[];http=[];by={k:{'direct':[],'http':[]} for k in ('regression','novel')}
    with tempfile.TemporaryDirectory() as temp:
        dist=Path(temp);(dist/'index.html').write_text('synthetic server fixture')
        with Server(dist) as server:
            url=f'http://127.0.0.1:{server.server_port}'
            worker=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.01});worker.start()
            try:
                opener=build_opener(ProxyHandler({}))
                for _ in range(repetitions):
                    for inp,expected,cohort in inputs:
                        start=time.perf_counter_ns();result=solve(inp);direct.append((time.perf_counter_ns()-start)/1e6)
                        by[cohort]['direct'].append(direct[-1])
                        if result['route']!=expected or result['model_calls']!=0:
                            raise RuntimeError('direct_route')
                        request=Request(url+API,data=json.dumps(inp,ensure_ascii=False).encode(),headers={'Origin':url,'Content-Type':'application/json'})
                        start=time.perf_counter_ns()
                        with opener.open(request,timeout=5) as response:
                            remote=json.load(response)
                        http.append((time.perf_counter_ns()-start)/1e6)
                        by[cohort]['http'].append(http[-1])
                        if result!=remote:
                            raise RuntimeError('http_mismatch')
            finally:
                server.shutdown();worker.join()
    return {'scope':'synthetic benchmark; no model calls; no educational accuracy claim',
            'python':platform.python_version(),'system':platform.system(),'machine':platform.machine(),
            'bank_questions':len(inputs),'regression_questions':len(old),'novel_questions':len(new),'repetitions':repetitions,'model_calls':0,
            'direct':stats(direct),'loopback_http':stats(http),'identical_direct_and_http':True,'cohorts':{k:{'direct':stats(v['direct']),'loopback_http':stats(v['http'])} for k,v in by.items()}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--record',action='store_true',help='Write fixed private qualification receipt')
    p.add_argument('--repetitions',type=int,default=5,choices=(1,5,10))
    a=p.parse_args()
    result=run(a.repetitions);raw=json.dumps(result,indent=2)+'\n'
    if a.record:
        evidence=ROOT.parents[1]/'.jp-evidence/stem'
        if evidence.resolve()!=evidence or not evidence.is_dir():
            raise ValueError('private_evidence_directory_required')
        with (evidence/'performance.json').open('x',encoding='utf-8') as handle:
            handle.write(raw)
    print(raw,end='')


if __name__=='__main__':
    main()
