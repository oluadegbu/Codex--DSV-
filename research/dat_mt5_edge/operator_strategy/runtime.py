"""Closed declarative operator rules. Offline fixture integration, not a broker adapter.

No user code, imports, expressions, credentials, service or transport can be configured.
Research labels are metadata; they never affect routing or risk admission.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
import re
from zoneinfo import ZoneInfo

from phase4.collector import unique
from phase6_2.readiness import decimal, positive, nonnegative
from phase7.simulator import Blocked, Controller, Signal, canonical

LABELS = ('OPERATOR_DEFINED_UNVALIDATED', 'EXPERIMENTAL', 'RESEARCH_SUPPORTED', 'INDEPENDENTLY_VALIDATED')
METRICS = ('higher_timeframe_context', 'regime', 'momentum', 'trend_strength', 'volatility',
           'spread', 'liquidity', 'signal_confidence', 'correlated_exposure', 'event_risk',
           'execution_conditions', 'recent_strategy_performance', 'drawdown', 'risk_utilization')
FRAMES = (60, 180, 300, 900, 3600)


def fields(obj, names):
    if type(obj) is not dict or set(obj) != set(names.split()):
        raise Blocked('invalid or unsupported configuration fields')


def integer(value, lo, hi):
    if type(value) is not int or not lo <= value <= hi:
        raise Blocked('integer out of bounds')


def operand(o, schema='DAT_OPERATOR_STRATEGY_V1'):
    fields(o, 'timeframe field period warmup_bars' if schema=='DAT_OPERATOR_STRATEGY_V2' else 'timeframe field period')
    if type(o['timeframe']) is not int or o['timeframe'] not in FRAMES or o['field'] not in ('close','sma','ema'):
        raise Blocked('unsupported timeframe/indicator')
    integer(o['period'], 1, 200)
    if o['field'] == 'close' and o['period'] != 1:
        raise Blocked('close has period one')
    if schema=='DAT_OPERATOR_STRATEGY_V2':
        integer(o['warmup_bars'],o['period'],1000)
        if o['field'] in ('close','sma') and o['warmup_bars']!=o['period']:raise Blocked('fixed close/SMA window required')


def condition(c, schema='DAT_OPERATOR_STRATEGY_V1'):
    fields(c, 'left op right')
    operand(c['left'],schema); operand(c['right'],schema)
    if c['op'] not in ('GT','LT'):
        raise Blocked('unsupported comparison')


@dataclass(frozen=True)
class Strategy:
    # Canonical bytes keep nested config immutable to callers and bind the definition.
    definition: str
    digest: str

    @property
    def config(self):
        return json.loads(self.definition)


def load_strategy(raw):
    if type(raw) is not bytes or not 0 < len(raw) <= 32768:
        raise Blocked('strategy payload size/type')
    c = json.loads(raw, object_pairs_hook=unique, parse_constant=lambda _: (_ for _ in ()).throw(Blocked('nonfinite JSON')))
    fields(c, 'schema id version enabled research_status instruments session entries exits risk management intelligence')
    if c['schema'] not in ('DAT_OPERATOR_STRATEGY_V1','DAT_OPERATOR_STRATEGY_V2') or type(c['enabled']) is not bool or c['research_status'] not in LABELS:
        raise Blocked('schema/status/enable')
    if type(c['id']) is not str or not re.fullmatch(r'[A-Za-z0-9_-]{1,24}', c['id']):
        raise Blocked('strategy identity')
    integer(c['version'], 1, 1000000)
    if type(c['instruments']) is not list or not 1 <= len(c['instruments']) <= 16 or any(type(x) is not str or not re.fullmatch(r'[A-Za-z0-9_.-]{1,32}',x) for x in c['instruments']) or len(set(c['instruments'])) != len(c['instruments']):
        raise Blocked('instruments')
    s=c['session']; fields(s, 'timezone weekdays start_minute end_minute')
    if type(s['timezone']) is not str: raise Blocked('timezone')
    ZoneInfo(s['timezone'])
    if type(s['weekdays']) is not list or not s['weekdays'] or len(set(s['weekdays'])) != len(s['weekdays']): raise Blocked('weekdays')
    for day in s['weekdays']: integer(day,0,6)
    integer(s['start_minute'],0,1439);integer(s['end_minute'],1,1440)
    if s['start_minute'] >= s['end_minute']: raise Blocked('split overnight session into explicit definitions')
    if type(c['entries']) is not list or not 1 <= len(c['entries']) <= 2: raise Blocked('entries')
    seen=set()
    for e in c['entries']:
        fields(e,'side all')
        if type(e['side']) is not int or e['side'] not in (-1,1) or e['side'] in seen: raise Blocked('entry direction')
        seen.add(e['side'])
        if type(e['all']) is not list or not 1 <= len(e['all']) <= 8: raise Blocked('conditions')
        for rule in e['all']: condition(rule,c['schema'])
    if type(c['exits']) is not list or len(c['exits']) > 8: raise Blocked('exits')
    for rule in c['exits']: condition(rule,c['schema'])
    r=c['risk'];fields(r,'max_risk stop_ticks target_ticks signal_life_ms')
    positive(r['max_risk']);integer(r['stop_ticks'],1,100000);integer(r['target_ticks'],1,100000);integer(r['signal_life_ms'],1,30000)
    m=c['management'];fields(m,'break_even_trigger_ticks trailing_trigger_ticks trailing_distance_ticks')
    for x in m.values(): integer(x,0,100000)
    if bool(m['trailing_trigger_ticks']) != bool(m['trailing_distance_ticks']): raise Blocked('trailing configuration')
    i=c['intelligence'];fields(i,'mode approved_min_multiplier required_metrics filters')
    if i['mode'] not in ('A','B','C') or not 0 < positive(i['approved_min_multiplier']) <= 1: raise Blocked('intelligence bounds')
    if type(i['required_metrics']) is not list or len(set(i['required_metrics'])) != len(i['required_metrics']) or any(x not in METRICS for x in i['required_metrics']): raise Blocked('required metrics')
    if type(i['filters']) is not list or len(i['filters']) > len(METRICS): raise Blocked('filters')
    for f in i['filters']:
        fields(f,'metric min max')
        if f['metric'] not in METRICS or decimal(f['min']) > decimal(f['max']): raise Blocked('filter bounds')
    text=canonical(c)
    return Strategy(text,hashlib.sha256(text.encode()).hexdigest())


@dataclass(frozen=True)
class Bar:
    # UTC epoch close time, not open time. Caller is a trusted closed-bar adapter.
    close_ms: int
    close: str


@dataclass(frozen=True)
class Observation:
    value: str
    asof_ms: int
    evidence: str


def value(o, bars, now):
    series=bars.get(o['timeframe'])
    if type(series) is not tuple or not o['period'] <= len(series) <= 1000: raise Blocked('missing/bounded indicator history')
    if 'warmup_bars' in o:
        operand(o,'DAT_OPERATOR_STRATEGY_V2')
        if len(series)<o['warmup_bars']:raise Blocked('fixed warmup incomplete')
        series=series[-o['warmup_bars']:]
    frame=o['timeframe']*1000
    previous=None
    closes=[]
    for b in series:
        if type(b) is not Bar or type(b.close_ms) is not int or b.close_ms < 0 or b.close_ms % frame or b.close_ms > now or (previous is not None and b.close_ms-previous != frame): raise Blocked('future/gapped/disordered closed bars')
        closes.append(positive(b.close));previous=b.close_ms
    if not 0 <= now-series[-1].close_ms < frame: raise Blocked('stale context')
    if o['field']=='close': return closes[-1]
    p=o['period'];v=sum(closes[:p])/p
    if o['field']=='sma': return sum(closes[-p:])/p
    alpha=Decimal(2)/Decimal(p+1)
    for x in closes[p:]: v += alpha*(x-v)
    return v


def matches(rule, bars, now):
    a=value(rule['left'],bars,now);b=value(rule['right'],bars,now)
    return a>b if rule['op']=='GT' else a<b


def assess(strategy, observations, now, requested_multiplier='1'):
    """Trusted supplied evidence only. No inferred confidence, risk increase or authority."""
    i=strategy.config['intelligence']
    if type(now) is not int or now < 0 or type(observations) is not dict or set(observations)-set(METRICS): raise Blocked('context schema')
    mult=positive(requested_multiplier)
    if not positive(i['approved_min_multiplier']) <= mult <= 1: raise Blocked('risk adjustment outside approved bounds')
    if i['mode']=='A' and mult != 1: raise Blocked('rules-first is advisory only')
    known={}
    for name,o in observations.items():
        if type(o) is not Observation or type(o.asof_ms) is not int or not 0 <= now-o.asof_ms <= 5000 or type(o.evidence) is not str or not 1 <= len(o.evidence) <= 128: raise Blocked('stale/missing context evidence')
        known[name]=decimal(o.value)
        if name=='signal_confidence' and not 0 <= known[name] <= 1: raise Blocked('confidence outside declared range')
        if name in ('drawdown','risk_utilization','spread','volatility','correlated_exposure') and known[name]<0: raise Blocked('negative risk observation')
    missing=set(i['required_metrics'])-set(known)
    if i['mode']!='A' and missing: raise Blocked('required intelligence unavailable')
    if i['mode']!='A':
        for f in i['filters']:
            if f['metric'] not in known or not decimal(f['min']) <= known[f['metric']] <= decimal(f['max']): raise Blocked('context filter denied or unknown')
    return {'multiplier':str(mult), 'observed_metrics':sorted(known), 'unknown_metrics':sorted(set(METRICS)-set(known)),
            'confidence':str(known['signal_confidence']) if 'signal_confidence' in known else None,
            'execution_authority':False}


def select_strategy(universe, operator_approved_digests, recommendations):
    """Mode C selection only from exact approved versions; no invented performance scores."""
    if type(universe) is not tuple or not universe or len(universe)>32 or len({s.digest for s in universe})!=len(universe): raise Blocked('universe')
    if type(recommendations) is not dict or not recommendations: raise Blocked('no selection evidence')
    approved=set(operator_approved_digests)
    eligible={s.digest:s for s in universe if s.digest in approved and s.config['enabled'] and s.config['intelligence']['mode']=='C'}
    if set(recommendations)-set(eligible): raise Blocked('selection outside approved universe')
    for digest,row in recommendations.items():
        fields(row,'score evidence')
        decimal(row['score'])
        if type(row['evidence']) is not str or not 1 <= len(row['evidence'])<=128: raise Blocked('selection evidence')
    best=sorted(recommendations,key=lambda d:(-decimal(recommendations[d]['score']),d))[0]
    return eligible[best]


class OperatorRuntime:
    """Single-owner offline facade. Hard Controller gates remain final and unchanged in strength."""
    def __init__(self, controller, strategy, approved_digest, *, mode='OFFLINE_FIXTURE'):
        if mode!='OFFLINE_FIXTURE' or type(controller) is not Controller: raise Blocked('no demo/live transport authorized or implemented')
        if type(strategy) is not Strategy or strategy.digest != approved_digest: raise Blocked('operator definition approval required')
        # Reparse to reject hand-constructed Strategy objects or inconsistent hashes.
        parsed=load_strategy(strategy.definition.encode())
        if parsed != strategy: raise Blocked('definition integrity')
        # Full definition identity cannot be reused under the same operator ID/version.
        c=parsed.config;key=c['id']+':'+str(c['version'])
        with controller.store.db:
            definitions=controller.store.get('operator_definitions') or {}
            if key in definitions and definitions[key]!=parsed.digest:raise Blocked('immutable strategy version reused with different definition')
            if key not in definitions:
                definitions[key]=parsed.digest
                controller.store.put('operator_definitions',definitions)
                controller.store.event('OPERATOR_DEFINITION_REGISTERED',{'strategy_id':c['id'],'version':c['version'],'definition_sha256':parsed.digest})
        self.controller=controller; self.strategy=parsed

    def set_enabled(self, enabled):
        """Durable entry-only operator switch; does not disable protective management."""
        if type(enabled) is not bool: raise Blocked('enable switch must be boolean')
        with self.controller.store.db:
            switches=self.controller.store.get('operator_enabled') or {}
            switches[self.strategy.digest]=enabled
            self.controller.store.put('operator_enabled',switches)
            self.controller.store.event('OPERATOR_ENTRY_SWITCH',{'definition_sha256':self.strategy.digest,'enabled':enabled})

    def _context(self, now, bars, *, entry=True):
        c=self.strategy.config
        if entry and (not c['enabled'] or not (self.controller.store.get('operator_enabled') or {}).get(self.strategy.digest,True)): raise Blocked('strategy disabled')
        self.controller._account();self.controller._fresh(now)
        if self.controller.broker.contract.symbol not in c['instruments']: raise Blocked('instrument restriction')
        if type(now) is not int or now<0: raise Blocked('clock')
        local=datetime.fromtimestamp(now/1000,timezone.utc).astimezone(ZoneInfo(c['session']['timezone']))
        s=c['session'];minute=local.hour*60+local.minute
        if entry and (local.weekday() not in s['weekdays'] or not s['start_minute']<=minute<s['end_minute']): raise Blocked('session restriction')
        if type(bars) is not dict or any(type(k) is not int or k not in FRAMES for k in bars): raise Blocked('timeframes')
        return c

    def enter(self, now, bars, observations, *, requested_multiplier='1'):
        c=self._context(now,bars);assessment=assess(self.strategy,observations,now,requested_multiplier)
        # Validate all configured entry operands before Boolean short-circuiting.
        for e in c['entries']:
            for r in e['all']:
                for leg in ('left','right'):
                    if c['schema']=='DAT_OPERATOR_STRATEGY_V1' and r[leg]['field']=='ema':raise Blocked('new EMA entries require V2 fixed warmup; retain V1 for original-position management')
                    value(r[leg],bars,now)
        sides=[e['side'] for e in c['entries'] if all(matches(r,bars,now) for r in e['all'])]
        if len(sides)!=1: raise Blocked('no unambiguous entry')
        q=self.controller._fresh(now);side=sides[0];tick=self.controller.broker.contract.tick_size
        basis=decimal(q['ask'] if side==1 else q['bid'])
        # Entry is always market, with attached protective stop and target.
        frames=sorted({r[leg]['timeframe'] for e in c['entries'] for r in e['all'] for leg in ('left','right')})
        signal_id='OP:'+hashlib.sha256(canonical([self.strategy.digest,side,[(k,bars[k][-1].close_ms) for k in frames]]).encode()).hexdigest()[:40]
        signal=Signal(signal_id,side,'MARKET',str(basis-side*tick*c['risk']['stop_ticks']),
                      str(basis+side*tick*c['risk']['target_ticks']),max(bars[k][-1].close_ms for k in frames)+c['risk']['signal_life_ms'])
        cap=positive(c['risk']['max_risk'])*decimal(assessment['multiplier'])
        # Persist full version ownership before potential dispatch; controller owns intent/retry logic.
        client_id='SIM-'+hashlib.sha256(signal.signal_id.encode()).hexdigest()[:24]
        owners=self.controller.store.get('operator_owners') or {}
        if client_id in owners and owners[client_id]!=self.strategy.digest: raise Blocked('ownership conflict')
        with self.controller.store.db:
            owners[client_id]=self.strategy.digest
            self.controller.store.put('operator_owners',owners)
            self.controller.store.event('OPERATOR_STRATEGY_BOUND', {'client_id':client_id,'definition_sha256':self.strategy.digest,'operator_claimed_research_status':c['research_status'],'research_certified':False})
        return self.controller.submit(signal,now,risk_cap=str(cap))

    def manage(self, client_id, now, bars):
        c=self._context(now,bars,entry=False)
        e=self.controller
        if e.store.get('halted') or e.store.get('stopped'): raise Blocked('halted/stopped')
        e._sync();row=e.broker.orders().get(client_id)
        if client_id not in e.store.get('orders') or row is None or row['status']!='OPEN': raise Blocked('unowned/non-open position')
        if not row['request']['signal_id'].startswith('OP:'): raise Blocked('not operator intent')
        # Ownership is bound separately at entry via a durable strategy event.
        owners=e.store.get('operator_owners') or {}
        if owners.get(client_id)!=self.strategy.digest: raise Blocked('strategy/version ownership mismatch')
        if c['exits'] and all(matches(r,bars,now) for r in c['exits']):
            return e.close_owned(client_id,now)
        q=e._fresh(now);r=row['request'];side=r['side'];tick=e.broker.contract.tick_size
        price=decimal(q['bid'] if side==1 else q['ask']);entry=decimal(row['entry']);gain=side*(price-entry)/tick
        stop=decimal(r['stop']);m=c['management']
        candidates=[stop]
        if m['break_even_trigger_ticks'] and gain>=m['break_even_trigger_ticks']: candidates.append(entry)
        if m['trailing_trigger_ticks'] and gain>=m['trailing_trigger_ticks']: candidates.append(price-side*tick*m['trailing_distance_ticks'])
        new=max(candidates) if side==1 else min(candidates)
        if side*(new-stop)>0:
            e.tighten(client_id,str(new),r['target'],now)
            return 'TIGHTENED'
        return 'UNCHANGED'
