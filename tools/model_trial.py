"""Run bounded synthetic bilingual model probes against an explicitly isolated local Ollama."""
import argparse
import json
import time
from jp.core import LocalProvider,tutor

QUESTIONS=[('mr','motion','2 kg वस्तूवर 10 N बल कार्य करते. त्वरण किती?'),('hi','motion','2 kg की वस्तु पर 10 N बल लगता है। त्वरण कितना है?'),('mr','linear','2x + 3 = 11 असल्यास x किती?'),('hi','linear','2x + 3 = 11 में x का मान क्या है?')]

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,required=True);parser.add_argument('--model',required=True);parser.add_argument('--digest',required=True);a=parser.parse_args()
    if a.port==11434:parser.error('shared Ollama port prohibited')
    provider=LocalProvider(a.port,a.model,a.digest)
    for lang,topic,q in QUESTIONS:
        start=time.monotonic();out=tutor({'language':lang,'topic':topic,'question':q},provider)
        print(json.dumps({'language':lang,'topic':topic,'elapsed_s':round(time.monotonic()-start,3),'answer':out['answer']},ensure_ascii=False),flush=True)
    print('PASS_MODEL_TRANSPORT_ONLY; bilingual accuracy and GPU resource impact require independent review')
if __name__=='__main__':main()
