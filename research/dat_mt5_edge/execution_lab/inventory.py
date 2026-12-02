"""Durable synthetic netting/hedging inventory evidence. Not an order gateway."""
from dataclasses import dataclass,asdict
from decimal import Decimal
import hashlib
from phase7.simulator import Ledger,Blocked,Policy,canonical
from phase6_2.readiness import positive,nonnegative,decimal
from execution_lab.economics import Spec,lots,margin,convert

@dataclass(frozen=True)
class Fill:
    deal_id:str
    position_id:str
    symbol:str
    owner:str
    side:int
    lots:str
    price:str
    commission:str
    timestamp_ms:int
    effect:str='FILL'

class Inventory:
    def __init__(self,path,mode,owners,*,spec=Spec(),initialize=False):
        spec.validate()
        if mode not in ('NETTING','HEDGING') or type(owners) is not tuple or not 1<=len(owners)<=8 or len(set(owners))!=len(owners):raise Blocked('account model/owners')
        if any(type(o) is not str or len(o)!=64 or any(c not in '0123456789abcdef' for c in o) for o in owners):raise Blocked('approved definition hashes')
        self.mode,self.owners,self.spec=mode,owners,spec
        self.store=Ledger(path,{'role':'OFFLINE_INVENTORY','account':asdict(Policy().identity),'mode':mode,'owners':list(owners),'spec':asdict(spec)},initialize)
        if self.store.was_new:
            with self.store.db:
                self.store.put('state',{'positions':{},'seen':{},'realized_pnl':'0','commission':'0','last_ms':-1,'halted':False})
        self.store.require(('state',))

    def _halt(self,reason):
        with self.store.db:
            s=self.store.get('state');s['halted']=True;self.store.put('state',s)
            self.store.event('INVENTORY_QUARANTINED',{'reason':reason})

    def apply(self,fill):
        try:return self._apply(fill)
        except (ValueError,ArithmeticError,TypeError):self._halt('INVALID_OR_AMBIGUOUS_FILL');raise

    def _apply(self,f):
        s=self.store.get('state')
        if s['halted']:raise Blocked('inventory quarantine persists')
        if type(f) is not Fill:raise Blocked('typed fill required')
        for x in (f.deal_id,f.position_id):
            if type(x) is not str or not 1<=len(x)<=64:raise Blocked('fill/position identity')
        fp=hashlib.sha256(canonical(asdict(f)).encode()).hexdigest()
        if f.deal_id in s['seen']:
            if s['seen'][f.deal_id]!=fp:raise Blocked('conflicting fill id')
            return s
        if len(s['seen'])>=1000:raise Blocked('fill budget')
        for x in (f.deal_id,f.position_id):
            if type(x) is not str or not 1<=len(x)<=64:raise Blocked('fill/position identity')
        if f.symbol!=self.spec.symbol or f.owner not in self.owners or type(f.side) is not int or f.side not in (-1,1):raise Blocked('foreign owner/symbol/side')
        if type(f.timestamp_ms) is not int or not 0<=f.timestamp_ms or f.timestamp_ms<s['last_ms']:raise Blocked('out-of-order evidence needs snapshot reconciliation')
        q=lots(f.lots);price=positive(f.price);fee=nonnegative(f.commission)
        if price%positive(self.spec.tick_size):raise Blocked('price grid')
        key=f.symbol if self.mode=='NETTING' else f.position_id
        p=s['positions'].get(key);realized=Decimal(0)
        if self.mode=='NETTING':
            if f.effect!='FILL':raise Blocked('netting requires signed fill semantics')
            if p is not None and (p['owner']!=f.owner or p['position_id']!=f.position_id):raise Blocked('netting cannot adopt another strategy/version/ticket')
            if p is None:p={'position_id':f.position_id,'owner':f.owner,'symbol':f.symbol,'side':f.side,'lots':'0','entry':str(price)}
            old=decimal(p['lots']);avg=decimal(p['entry'])
            if p['side']==f.side:
                p['entry']=str((avg*old+price*q)/(old+q));p['lots']=str(old+q)
            else:
                closed=min(old,q);realized=p['side']*(price-avg)*closed*positive(self.spec.contract_size)
                if q<old:p['lots']=str(old-q)
                elif q==old:p=None
                else:p.update(side=f.side,lots=str(q-old),entry=str(price))
        else:
            if f.effect not in ('OPEN','CLOSE'):raise Blocked('hedging requires explicit open/close')
            if f.effect=='OPEN':
                if p is not None and (p['owner']!=f.owner or p['side']!=f.side):raise Blocked('hedge ticket ownership/side mismatch')
                if p is None:p={'position_id':f.position_id,'owner':f.owner,'symbol':f.symbol,'side':f.side,'lots':'0','entry':str(price)}
                old=decimal(p['lots']);p['entry']=str((decimal(p['entry'])*old+price*q)/(old+q));p['lots']=str(old+q)
            else:
                if p is None or p['owner']!=f.owner or p['side']!=-f.side or q>decimal(p['lots']):raise Blocked('unowned/over-close hedge')
                realized=p['side']*(price-decimal(p['entry']))*q*positive(self.spec.contract_size)
                left=decimal(p['lots'])-q
                if left:p['lots']=str(left)
                else:p=None
        if p is None:s['positions'].pop(key,None)
        else:s['positions'][key]=p
        s['realized_pnl']=str(decimal(s['realized_pnl'])+realized-fee);s['commission']=str(decimal(s['commission'])+fee)
        s['last_ms']=f.timestamp_ms;s['seen'][f.deal_id]=fp
        with self.store.db:self.store.put('state',s);self.store.event('SYNTHETIC_INVENTORY_FILL',{'fill':asdict(f),'state':s})
        return s

    def view(self,bid,ask,quotes,now):
        s=self.store.get('state');b,a=positive(bid),positive(ask)
        if b>a or b%positive(self.spec.tick_size) or a%positive(self.spec.tick_size):raise Blocked('quote')
        issues=[];required=Decimal(0);unrealized=Decimal(0)
        if s['halted']:issues.append('INVENTORY_QUARANTINED')
        if len(s['positions'])>Policy().max_positions:issues.append('HARD_POSITION_CAP_EXCEEDED')
        if a-b>positive(Policy().max_spread):issues.append('HARD_SPREAD_CAP_EXCEEDED')
        for p in s['positions'].values():
            qty=decimal(p['lots'])
            if qty>decimal(Policy().max_lot):issues.append('HARD_LOT_CAP_EXCEEDED');continue
            required+=margin(self.spec,str(qty),str(a),'USD',quotes,now)
            raw=p['side']*((b if p['side']==1 else a)-decimal(p['entry']))*qty*positive(self.spec.contract_size)
            unrealized+=convert(raw,self.spec.pnl_currency,'USD',quotes,now)
        realized=convert(s['realized_pnl'],self.spec.pnl_currency,'USD',quotes,now)
        return {'scope':'OFFLINE_INVENTORY_EVIDENCE','mode':self.mode,'positions':s['positions'],
                'gross_margin_reserve':None if 'HARD_LOT_CAP_EXCEEDED' in issues else str(required),
                'realized_usd':str(realized),'unrealized_usd':str(unrealized),'issues':issues,
                'flat_inventory_in_fixture_model':not s['positions'] and not s['halted'],
                'execution_authority':False,'broker_state_verified':False}

    def close(self):self.store.close()
