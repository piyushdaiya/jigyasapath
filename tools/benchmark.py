"""Measure demo latency or actual admitted local model latency; no quality claim."""
import argparse
import json
import os
import statistics
import time
from jp.core import LocalProvider, tutor

parser = argparse.ArgumentParser()
parser.add_argument('--live', action='store_true')
args = parser.parse_args()
provider = LocalProvider(int(os.environ['JP_OLLAMA_PORT']), os.environ['JP_MODEL'], os.environ['JP_MODEL_DIGEST']) if args.live else None
questions = [('mr', 'motion', '2 kg वस्तुमानावर 10 N बल लागल्यास त्वरण किती?'), ('hi', 'motion', '2 kg द्रव्यमान पर 10 N बल से त्वरण कितना?'), ('mr', 'linear', '2x + 3 = 11 सोडवा.'), ('hi', 'linear', '2x + 3 = 11 हल करें।')]
times = []
for lang, topic, question in questions * (2 if args.live else 2500):
    start = time.perf_counter()
    result = tutor({'language': lang, 'topic': topic, 'question': question}, provider)
    elapsed = (time.perf_counter() - start) * 1000
    times.append(elapsed)
    if args.live:
        print(json.dumps({'language': lang, 'topic': topic, 'elapsed_ms': round(elapsed, 2), 'answer': result['answer']}, ensure_ascii=False))
print(json.dumps({'mode': 'live-model' if args.live else 'demo-function-only', 'samples': len(times), 'median_ms': statistics.median(times), 'p95_ms': sorted(times)[int(.95 * (len(times)-1))]}))
