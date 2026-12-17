"""Measure cached signed assertion validation (not network latency)."""
import argparse
import json
from pathlib import Path
import statistics
import time
from test_access import CONFIG, cache, headers, sign
from pilot_r6c.access import verify

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    token=headers(sign())
    c=cache()
    verify(token,CONFIG,c)
    values=[]
    for _ in range(500):
        start=time.perf_counter_ns()
        verify(token,CONFIG,c)
        values.append((time.perf_counter_ns()-start)/1e6)
    p95=sorted(values)[474]
    record={'scope':'cached_rs256_signature_and_claim_validation','samples':len(values),
            'median_ms':statistics.median(values),'p95_ms':p95,'max_ms':max(values),'limit_p95_ms':25}
    args.output.write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(record))
    if p95>25:raise SystemExit('cached_verify_latency_gate')
if __name__=='__main__':main()
