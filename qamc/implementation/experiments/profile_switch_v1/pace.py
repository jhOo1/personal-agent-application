"""Measure real requests only. Neither contents nor raw headers go to the timing log."""
from collections import Counter
import json
from collections import deque
import math
from pathlib import Path
from statistics import median
import threading
import time
from qamc.ustc import USTCClient, USTCError, final_text


class MeasuredClient(USTCClient):
    """One shared 61-second sliding window per key, including all retried requests."""
    def __init__(self, directory, *, rpm=20, per_key=15, **options):
        if not 1 <= rpm <= 20 or not 1 <= per_key <= 15:
            raise ValueError('Maximum 20 RPM and 15 concurrent requests per key')
        super().__init__(rpm=rpm,concurrency=per_key,wait_on_limit=True,timeout=150,**options)
        self.file = Path(directory)/'timings.jsonl'
        self.lock = threading.Lock()
        self.stage = 'default'
        self.pending = 0
        self.max_level = self.max_workers
        self.last_cut = float('-inf')
        self.start = time.time()
        self.aborted = False
        if self.file.exists():
            prior = [json.loads(s) for s in self.file.read_text().splitlines()]
            self.rest_until(max((s['start'] for s in prior),default=0)+61)

    @staticmethod
    def rest_until(t):
        time.sleep(max(0,t-time.time()))

    def _observe_headers(self,response):
        self._local.status = response.status
        self._local.limits = {}
        for field in ('x-ratelimit-limit-requests','x-ratelimit-limit-tokens',
                      'x-ratelimit-limit-concurrency','retry-after'):
            value=response.getheader(field)
            if isinstance(value,str) and value.isdigit() and len(value)<=12:
                self._local.limits[field]=int(value)

        self._local.category=None
        if response.status in (404,500,502,503,504):
            # Do not emit the response body, which may contain identifiers.
            text=response.read(8192).decode('utf8','ignore').lower()
            for reason,terms in [('capacity',('no healthy','no available','cooldown','overloaded','capacity','可用渠道','无可用','temporarily unavailable')),
                                 ('budget',('budget','quota','额度','余额')),
                                 ('timeout',('timeout','timed out','超时')),
                                 ('route',('model not found','unknown model','invalid model','not exist','不存在')),
                                 ('input',('context length','max_tokens','input too long'))]:
                if any(t in text for t in terms):
                    self._local.category=reason
                    break
            else:
                self._local.category='other'
        limits=self._local.limits
        if limits:
            with self._turn:
                # Resolve ambiguous advertised limits conservatively across all slots.
                n=len(self._keys)
                if 'x-ratelimit-limit-requests' in limits:
                    rpm=limits['x-ratelimit-limit-requests']//n
                    if rpm<1:
                        self.aborted=True
                    for state in self._keys:
                        if 0<rpm<state.starts.maxlen:
                            state.starts=deque(state.starts,maxlen=rpm)
                if 'x-ratelimit-limit-concurrency' in limits:
                    cap=limits['x-ratelimit-limit-concurrency']//n
                    if cap<1:
                        self.aborted=True
                    else:
                        self._concurrency=min(self._concurrency,cap)
                        self.max_level=min(self.max_level,self.max_workers)

    def _pause(self,delay):
        # A burst of 429 responses can describe one quota window. Advance
        # the deadline for every reply, but lower concurrency only once.
        with self._turn:
            now=time.monotonic()
            for state in self._keys:
                state.paused_until=max(state.paused_until,now+delay)
            if now-self.last_cut>=61:
                self._concurrency=max(1,min(8,self._concurrency//2))
                self.max_level=min(self.max_level,self.max_workers)
                self.last_cut=now
            self._turn.notify_all()

    def _wait_turn(self,pinned=None):
        if self.aborted:
            raise RuntimeError('Quota or service pause, keep the current receipts')
        return super()._wait_turn(pinned)

    def _send(self,path,body,headers,attempt):
        if self.aborted:
            raise RuntimeError('Quota or service pause, keep the current receipts')
        self._local.category=None
        self._local.status=None
        self._local.limits={}
        t=time.monotonic()
        row=dict(stage=getattr(threading.current_thread(),"pace_label",self.stage),start=time.time(),slot=self.last_key_index+1,
                 model=json.loads(body)['model'],retry=attempt,ok=False,timeout=False)
        with self.lock:
            self.pending+=1
            row['overlap']=self.pending
        try:
            data,delay=super()._send(path,body,headers,attempt)
            if delay:
                # Shared ceilings are possible. Back off every slot without key switching.
                self._pause(delay)
                if delay>180 or attempt>=1 or self._local.status!=429:
                    self.aborted=True
                    raise RuntimeError('Provider limit, stop before further attempts')
            else:
                final_text(data)
                row['ok']=True
                row['tokens']=(data.get('usage') or {}).get('total_tokens')
            return data,delay
        except USTCError as err:
            row['timeout']='timeout' in str(err).lower()
            if self._local.status in (404,500) or self._local.category=='budget':
                self.aborted=True
                raise RuntimeError('Provider route unavailable. Stop and keep prior receipts.') from None
            if self._local.status in (401,402,403):
                self.aborted=True
                raise RuntimeError('No available quota or permission') from None
            if row['timeout'] or self._local.status==503:
                with self._turn:
                    for state in self._keys:
                        state.paused_until=max(state.paused_until,time.monotonic()+5)
                    self.max_level=min(self.max_level,24)
                    self._concurrency=min(self._concurrency,8)
            raise
        finally:
            row.update(elapsed=time.monotonic()-t,status=self._local.status,
                       limits=self._local.limits,category=self._local.category)
            with self.lock:
                self.pending-=1
                with self.file.open('a',encoding='utf8') as f:
                    f.write(json.dumps(row,separators=(',',':'))+'\n')

    def load_stage(self,name,workers):
        self.stage=name
        return min(workers,self.max_level)

    def new_window(self):
        # Only for comparing a complete batch with a fresh 61-second allowance.
        with self._turn:
            deadline=max((s.starts[-1] for s in self._keys if s.starts),default=0)+61
        time.sleep(max(0,deadline-time.monotonic()))


def summary(events):
    if not events:
        return {}
    elapsed = [r['elapsed'] for r in events]
    end = [r['start']+r['elapsed'] for r in events]
    good = sorted(t for t,r in zip(end,events) if r['ok'])
    span=max(end)-min(r['start'] for r in events)
    peak=max((sum(t-60<x<=t for x in good) for t in good),default=0)
    return dict(attempts=len(end),valid=len(good),seconds=round(span,2),
                peak=max(r['overlap'] for r in events),peak_60_success=peak,
                per_minute_with_window=round(60*len(good)/max(61,span),2),
                p50=round(median(elapsed),2),p95=round(sorted(elapsed)[math.ceil(.95*len(end))-1],2),
                limited=sum(r['status']==429 for r in events),
                timeouts=sum(r['timeout'] for r in events),
                slots=dict(Counter(r['slot'] for r in events)),
                by_model=dict(Counter(r['model'] for r in events)))


def report(path):
    rows=[json.loads(x) for x in Path(path).read_text().splitlines()]
    for tag in dict.fromkeys(r['stage'] for r in rows):
        print(tag,summary([r for r in rows if r['stage']==tag]),flush=True)
    print('All',summary(rows),'Limits advertised',set(str(r['limits']) for r in rows if r['limits']))


if __name__=='__main__':
    import sys
    report(sys.argv[1])
