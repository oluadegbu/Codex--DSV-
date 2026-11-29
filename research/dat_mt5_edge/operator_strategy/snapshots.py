"""Owned synthetic order/deal/position snapshot reconciliation, never a mutation API."""
from dataclasses import dataclass,asdict
from decimal import Decimal
import hashlib
from phase7.simulator import Blocked, Policy, fixture_contract, canonical
from phase6_2.readiness import positive,nonnegative,decimal
from operator_strategy.adapter_events import reconcile_events


@dataclass(frozen=True)
class Deal:
    deal_id:str
    client_id:str
    position_id:str
    effect:str
    side:int
    lots:str
    price:str
    commission:str
    timestamp_ms:int
    owner_digest:str


@dataclass(frozen=True)
class Position:
    position_id:str
    client_id:str
    side:int
    lots:str
    entry:str
    stop:str|None
    target:str|None
    owner_digest:str


@dataclass(frozen=True)
class Snapshot:
    sequence:int
    timestamp_ms:int
    account:str
    server:str
    symbol:str
    remaining_lots:str
    bid:str
    ask:str
    deals:tuple
    positions:tuple


def reconcile_snapshot(intent,events,snapshot,owner,now,max_risk='2'):
    if type(snapshot) is not Snapshot or type(now) is not int or now<0 or type(snapshot.timestamp_ms) is not int or not 0<=now-snapshot.timestamp_ms<=5000:raise Blocked('stale/future snapshot')
    if type(snapshot.sequence) is not int or snapshot.sequence<1 or type(owner) is not str or len(owner)!=64 or any(x not in '0123456789abcdef' for x in owner):raise Blocked('snapshot identity')
    if (snapshot.account,snapshot.server,snapshot.symbol)!=(intent['account'],intent['server'],intent['symbol']):raise Blocked('account/symbol mismatch')
    if type(snapshot.deals) is not tuple or len(snapshot.deals)>1000 or type(snapshot.positions) is not tuple or len(snapshot.positions)>Policy().max_positions:raise Blocked('snapshot bounds')
    view=reconcile_events(intent,events);c=fixture_contract();tick=c.tick_size
    bid,ask=positive(snapshot.bid),positive(snapshot.ask)
    if bid>ask or bid%tick or ask%tick:raise Blocked('invalid snapshot quote')
    remaining=nonnegative(snapshot.remaining_lots)
    if remaining!=decimal(view['unresolved_lots']):raise Blocked('order remainder mismatch')
    entry_qty=exit_qty=weighted=commission=expected_commission=Decimal(0);ids=set();position_ids=set();last_stamp=-1
    for d in snapshot.deals:
        if type(d) is not Deal or type(d.deal_id) is not str or not 1<=len(d.deal_id)<=64 or d.deal_id in ids:raise Blocked('duplicate/invalid deal')
        ids.add(d.deal_id)
        if d.client_id!=intent['client_id'] or d.owner_digest!=owner or type(d.position_id) is not str or not 1<=len(d.position_id)<=64:raise Blocked('foreign deal/version')
        position_ids.add(d.position_id)
        if type(d.timestamp_ms) is not int or not last_stamp<=d.timestamp_ms<=snapshot.timestamp_ms or d.timestamp_ms<0:raise Blocked('deal timestamp')
        last_stamp=d.timestamp_ms
        q,p=positive(d.lots),positive(d.price)
        if q%Decimal('0.01') or p%tick or d.effect not in ('ENTRY','EXIT') or type(d.side) is not int or d.side!=(intent['side'] if d.effect=='ENTRY' else -intent['side']):raise Blocked('deal side/units')
        commission+=nonnegative(d.commission);expected_commission+=q*c.commission_per_side
        if d.effect=='ENTRY':
            if exit_qty:raise Blocked('entry after exit requires late-fill/netting reconciliation')
            entry_qty+=q;weighted+=q*p
        else:
            exit_qty+=q
            if exit_qty>entry_qty:raise Blocked('exit before corresponding entry')
    if len(position_ids)>1 or entry_qty!=decimal(view['confirmed_filled_lots']) or exit_qty>entry_qty:raise Blocked('deal/fill quantity mismatch')
    outstanding=entry_qty-exit_qty
    if bool(outstanding)!=bool(snapshot.positions):raise Blocked('missing/unexpected position')
    risk=Decimal(0);problems=[]
    if commission!=expected_commission:problems.append('REPORTED_COMMISSION_CONTRACT_MISMATCH')
    if ask-bid>positive(Policy().max_spread):problems.append('SPREAD_EXCEEDS_HARD_FIXTURE_LIMIT')
    for p in snapshot.positions:
        if type(p) is not Position or p.position_id not in position_ids or p.client_id!=intent['client_id'] or p.owner_digest!=owner or type(p.side) is not int or p.side!=intent['side']:raise Blocked('foreign position/version')
        qty,entry=positive(p.lots),positive(p.entry)
        if qty!=outstanding or entry!=weighted/entry_qty:raise Blocked('position/deal inventory mismatch')
        if p.stop is None or p.target is None:problems.append('UNPROTECTED_FILLED_EXPOSURE');continue
        stop,target=positive(p.stop),positive(p.target)
        mark=bid if p.side==1 else ask
        if stop%tick or target%tick or not p.side*(mark-stop)>0 or not p.side*(target-mark)>0:problems.append('INVALID_PROTECTION');continue
        risk+=qty*((max(Decimal(0),p.side*(entry-stop))+tick)/tick*c.tick_value+2*c.commission_per_side)
    if risk>min(positive(max_risk),positive(Policy().max_open_risk)):problems.append('MODELED_OPEN_RISK_BREACH')
    if remaining:problems.append('UNFILLED_RESERVATION_RISK_NOT_CERTIFIED')
    if view['sequence_gap']:problems.append('EVENT_SEQUENCE_GAP')
    return {'scope':'OWNED_SYNTHETIC_SNAPSHOT_ONLY','filled_lots':str(entry_qty),'closed_lots':str(exit_qty),'open_lots':str(outstanding),
            'modeled_open_risk':None if any('PROTECT' in x for x in problems) else str(risk),'reported_commission':str(commission),
            'problems':problems,'decision':'HALT_RECONCILE_PROTECT_OR_REDUCE' if problems else 'CONSISTENT_FIXTURE_EVIDENCE',
            'flat_evidence_in_fixture_model':not outstanding and not remaining and not view['sequence_gap'],
            'execution_authority':False,'broker_flat_independently_verified':False}


def apply_snapshot(replay,snapshot,owner,now,max_risk='2'):
    if replay.owner_digest is None or replay.owner_digest!=owner:raise Blocked('original replay owner must be pinned before event processing')
    result=reconcile_snapshot(replay.intent,tuple(replay.store.get('events')),snapshot,owner,now,max_risk)
    digest=hashlib.sha256(canonical(asdict(snapshot)).encode()).hexdigest()
    with replay.store.db:
        old=replay.store.get('position_snapshot')
        if old and snapshot.sequence<=old['sequence']:
            if snapshot.sequence==old['sequence'] and digest==old['digest'] and owner==old['owner'] and result==old['result']:return result
            raise Blocked('snapshot replay/conflict or changed risk scope')
        if old and old['owner']!=owner:raise Blocked('snapshot owner rebound')
        replay.store.put('position_snapshot',{'sequence':snapshot.sequence,'digest':digest,'owner':owner,'result':result})
        replay.store.event('OWNED_PARTIAL_POSITION_RECONCILED',{'snapshot_sha256':digest,'owner_digest':owner,'result':result})
    return result
