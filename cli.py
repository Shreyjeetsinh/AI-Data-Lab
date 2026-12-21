"""Run one project from JSON, export an example, or count a raw frame stream."""
import argparse
import json
import sys
import os
import server
from catalog import defaults,tools
from projects import vision
import numpy as np


def stream(fps,line,threshold):
    def feed():
        while True:
            raw=sys.stdin.buffer.read(128*72)
            if not raw:
                return
            if len(raw)!=128*72:
                raise ValueError("Incomplete grayscale frame.")
            yield np.frombuffer(raw,dtype=np.uint8).reshape(72,128)
    def emit(event):
        print(json.dumps(event),flush=True)
    vision.process(feed(),line,threshold,fps,emit=emit)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project',choices=list(tools))
    parser.add_argument('--example',action='store_true')
    parser.add_argument('--stream',action='store_true')
    parser.add_argument('--fps',type=float,default=8)
    parser.add_argument('--line',type=int,default=64)
    parser.add_argument('--threshold',type=int,default=170)
    args=parser.parse_args()
    if server.private or os.getenv('ORDERS_URL') or os.getenv('CHAT_KEY'):
        parser.error("CLI is for local use only.")
    if args.example:
        print(json.dumps(defaults(args.project),indent=2))
    elif args.stream:
        if args.project!='vision' or not (1<=args.fps<=60 and 8<=args.line<=120 and 1<=args.threshold<=255):
            parser.error("Use vision with fps 1–60, line 8–120 and threshold 1–255.")
        stream(args.fps,args.line,args.threshold)
    else:
        raw=sys.stdin.buffer.read(2000001)
        if len(raw)>2000000:
            parser.error("Input must be at most 2 MB.")
        resp=server.process(args.project,raw,'sample-1')
        print(json.dumps(json.loads(resp.body),indent=2))
        sys.exit(int(resp.status_code>=400))
