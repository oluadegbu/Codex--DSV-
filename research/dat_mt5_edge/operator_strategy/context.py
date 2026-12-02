"""Registered OFFLINE context fixtures with explicit units/provenance and reductions.

No provider authentication or live confidence calibration is claimed. Legacy raw
Observation remains a fixture API, never a production data-admission boundary.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
import json
from zoneinfo import ZoneInfo
from phase4.collector import unique
from phase6_2.readiness import decimal, positive, nonnegative
from phase7.simulator import Blocked, canonical
from operator_strategy.runtime import Observation, value

UNITS={'volatility':'RETURN_FRACTION','momentum':'RETURN_FRACTION','spread':'PRICE',
       'risk_utilization':'FRACTION','drawdown':'USD','signal_confidence':'PROBABILITY'}


@dataclass(frozen=True)
class FixturePolicy:
    source_id: str
    symbol: str
    provenance_ref: str
    max_age_ms: int=5000
    calibration_ref: str=''

    def validate(self):
        if type(self.source_id) is not str or not self.source_id.startswith('FIXTURE_') or len(self.source_id)>64:
            raise Blocked('registered fixture source only')
        if self.symbol!='TESTCFD' or type(self.provenance_ref) is not str or not 1<=len(self.provenance_ref)<=128:
            raise Blocked('fixture symbol/provenance')
        if type(self.max_age_ms) is not int or not 0<self.max_age_ms<=5000:raise Blocked('context age bound')


def decode_context(raw,policy,now):
    policy.validate()
    if type(now) is not int or now<0 or type(raw) is not bytes or not 0<len(raw)<=16384:raise Blocked('context bounds')
    c=json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _: (_ for _ in ()).throw(Blocked('nonfinite context')))
    if type(c) is not dict or set(c)!={'schema','source_id','symbol','provenance_ref','quality','metrics'}:raise Blocked('context fields')
    if c['schema']!='DAT_CONTEXT_FIXTURE_V1' or (c['source_id'],c['symbol'],c['provenance_ref'])!=(policy.source_id,policy.symbol,policy.provenance_ref) or c['quality']!='VERIFIED_SYNTHETIC_FIXTURE':raise Blocked('source/unit/provenance quality binding')
    if type(c['metrics']) is not dict or not 1<=len(c['metrics'])<=len(UNITS):raise Blocked('metrics bound')
    observations={}
    for metric,row in c['metrics'].items():
        if metric not in UNITS or type(row) is not dict or set(row)!={'value','unit','asof_ms','calibration_ref'}:raise Blocked('metric schema')
        if row['unit']!=UNITS[metric] or type(row['asof_ms']) is not int or not 0<=now-row['asof_ms']<=policy.max_age_ms:raise Blocked('incompatible units/stale/future metric')
        d=decimal(row['value'])
        if metric!='momentum' and d<0:raise Blocked('negative risk quantity')
        if metric=='signal_confidence':
            if not 0<=d<=1 or not policy.calibration_ref or row['calibration_ref']!=policy.calibration_ref:raise Blocked('unavailable confidence calibration')
        elif row['calibration_ref']!='':raise Blocked('unexpected calibration field')
        observations[metric]=Observation(str(d),row['asof_ms'],policy.provenance_ref)
    return observations


def market_fixture(policy,bars,now,bid,ask,*,used_risk='0',risk_cap='1'):
    """Only measured synthetic returns/spread/utilization. Never invent confidence."""
    policy.validate()
    if type(bars) is not tuple or not 3<=len(bars)<=1000:raise Blocked('return history')
    value({'timeframe':60,'field':'sma','period':len(bars)},{60:bars},now)
    b,a=positive(bid),positive(ask)
    if b>a:raise Blocked('crossed quote')
    returns=[positive(bars[i].close)/positive(bars[i-1].close)-1 for i in range(1,len(bars))]
    mean=sum(returns)/len(returns)
    vol=(sum((x-mean)**2 for x in returns)/(len(returns)-1)).sqrt()
    metrics={'volatility':(vol,bars[-1].close_ms),'momentum':(positive(bars[-1].close)/positive(bars[0].close)-1,bars[-1].close_ms),
             'spread':(a-b,now),'risk_utilization':(nonnegative(used_risk)/positive(risk_cap),now)}
    raw={'schema':'DAT_CONTEXT_FIXTURE_V1','source_id':policy.source_id,'symbol':policy.symbol,'provenance_ref':policy.provenance_ref,
         'quality':'VERIFIED_SYNTHETIC_FIXTURE','metrics':{name:{'value':str(v),'unit':UNITS[name],'asof_ms':at,'calibration_ref':''} for name,(v,at) in metrics.items()}}
    return canonical(raw).encode()


def session_fixture(now,zone):
    if type(now) is not int or now<0:raise Blocked('session clock')
    local=datetime.fromtimestamp(now/1000,timezone.utc).astimezone(ZoneInfo(zone))
    return {'timezone':zone,'local_date':local.date().isoformat(),'minute':local.hour*60+local.minute,'utc_offset_seconds':int(local.utcoffset().total_seconds())}


def reduction(strategy,observations,thresholds):
    """Thresholds are explicit operator-approved fixture settings, not learned scores."""
    if type(thresholds) is not tuple or len(thresholds)>3:raise Blocked('reduction policy bound')
    mult=Decimal(1);seen=set()
    for row in thresholds:
        if type(row) is not dict or set(row)!={'metric','above','multiplier'} or row['metric'] not in ('volatility','spread','risk_utilization') or row['metric'] in seen:raise Blocked('reduction policy schema')
        metric=row['metric'];seen.add(metric)
        threshold=nonnegative(row['above']);factor=positive(row['multiplier'])
        if factor>1:raise Blocked('risk increase forbidden')
        if metric not in observations:
            if strategy.config['intelligence']['mode']=='A':continue
            raise Blocked('required reduction evidence unavailable')
        if decimal(observations[metric].value)>threshold:mult=min(mult,factor)
    if strategy.config['intelligence']['mode']=='A':return '1'
    if mult<positive(strategy.config['intelligence']['approved_min_multiplier']):raise Blocked('required reduction below operator floor: abort, do not round risk up')
    return str(mult)


def enter_with_context(runtime,now,bars,raw,policy,thresholds=()):
    observations=decode_context(raw,policy,now)
    q=runtime.controller._fresh(now)
    if 'spread' in observations and decimal(observations['spread'].value)!=decimal(q['ask'])-decimal(q['bid']):raise Blocked('context/executable quote spread mismatch')
    return runtime.enter(now,bars,observations,requested_multiplier=reduction(runtime.strategy,observations,thresholds))
