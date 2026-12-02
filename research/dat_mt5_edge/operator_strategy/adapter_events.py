"""Offline async/partial-fill contract prototype. Pure evidence reducer, no transport.

Not integrated into the atomic SimBroker. Never authorizes a send/retry or treats
missing acknowledgements as rejection. Real broker event semantics need review.
"""
from decimal import Decimal
from phase6_2.readiness import positive, nonnegative
from phase7.simulator import Blocked, Policy, canonical

FIELDS={'sequence','event_id','account','server','symbol','client_id','side',
        'requested_lots','cumulative_lots','status'}
STATES={'ACK','PARTIAL','FILLED','REJECTED','CANCELLED'}


def reconcile_events(intent, events):
    expected={'account','server','symbol','client_id','side','requested_lots'}
    if type(intent) is not dict or set(intent)!=expected or type(events) is not tuple or len(events)>1000:
        raise Blocked('bounded closed event contract required')
    identity=Policy().identity
    if intent['account']!=identity.account or intent['server']!=identity.server or intent['symbol']!='TESTCFD':
        raise Blocked('synthetic identity only; no account fallback')
    if type(intent['side']) is not int or intent['side'] not in (-1,1): raise Blocked('side')
    if type(intent['client_id']) is not str or not 1<=len(intent['client_id'])<=64: raise Blocked('intent identity')
    total=positive(intent['requested_lots'])
    if total<Decimal('0.01') or total>Decimal('0.10') or total%Decimal('0.01'):
        raise Blocked('fixture quantity bounds')
    seen={};ids=set();previous=0;filled=Decimal(0);status='UNKNOWN';gap=False;terminal=False
    for row in events:
        if type(row) is not dict or set(row)!=FIELDS: raise Blocked('event fields')
        seq=row['sequence'];eid=row['event_id']
        if type(seq) is not int or not 1<=seq<=1000000 or type(eid) is not str or not 1<=len(eid)<=64:
            raise Blocked('event sequence/identity')
        fingerprint=canonical(row)
        if seq in seen:
            if fingerprint!=seen[seq]: raise Blocked('conflicting duplicate sequence')
            continue
        if eid in ids or seq<=previous: raise Blocked('reused event id or backward sequence')
        for key in expected:
            if type(row[key]) is not type(intent[key]) or row[key]!=intent[key]: raise Blocked('event intent/account mismatch')
        if row['status'] not in STATES: raise Blocked('unknown event state')
        amount=nonnegative(row['cumulative_lots'])
        if amount<filled or amount>total or amount%Decimal('0.01'): raise Blocked('invalid cumulative fill')
        if terminal: raise Blocked('new event after terminal: independent snapshot reconciliation required')
        state=row['status']
        if ((state in ('ACK','REJECTED') and amount!=0) or
            (state=='PARTIAL' and not 0<amount<total) or
            (state=='FILLED' and amount!=total)):
            raise Blocked('state/fill inconsistency')
        if state=='ACK' and status!='UNKNOWN': raise Blocked('acknowledgement regressed')
        gap=gap or seq!=previous+1
        seen[seq]=fingerprint;ids.add(eid);previous=seq;filled=amount;status=state
        terminal=state in ('FILLED','REJECTED','CANCELLED')
    residual=Decimal(0) if terminal else total-filled
    return {'scope':'OFFLINE_EVENT_CONTRACT_PROTOTYPE', 'status':status,
            'confirmed_filled_lots':str(filled),'unresolved_lots':str(residual),
            'sequence_gap':gap,'unique_events':len(seen),
            'reconciliation_required':gap or not terminal,
            'risk_reduction_review_required':filled>0,
            'submission_retry_allowed':False,'execution_authority':False,
            'broker_state_independently_verified':False}
