"""Synthetic contract margin/FX arithmetic. Not a broker margin or account authority."""
from dataclasses import dataclass
from decimal import Decimal,ROUND_FLOOR,ROUND_CEILING
import re
from phase7.simulator import Blocked,Policy
from phase6_2.readiness import decimal,positive,nonnegative


def currency(c):
    if type(c) is not str or not re.fullmatch('[A-Z]{3}',c):raise Blocked('currency code')


@dataclass(frozen=True)
class FX:
    base:str
    quote:str
    bid:str
    ask:str
    asof_ms:int
    source:str='FIXTURE_FX'


def convert(amount,source,target,quotes,now,*,reserve=False,quantum='0.01'):
    currency(source);currency(target)
    value=decimal(amount);unit=positive(quantum)
    if type(now) is not int or now<0 or type(quotes) is not tuple or len(quotes)>16 or type(reserve) is not bool:raise Blocked('FX bounds')
    if reserve and value<0:raise Blocked('negative reserve')
    pairs=set()
    for q in quotes:
        if type(q) is not FX:raise Blocked('FX type')
        currency(q.base);currency(q.quote)
        if q.base==q.quote or (q.base,q.quote) in pairs or (q.quote,q.base) in pairs:raise Blocked('ambiguous FX route')
        pairs.add((q.base,q.quote))
    if source!=target:
        matches=[q for q in quotes if (q.base,q.quote) in ((source,target),(target,source))]
        if len(matches)!=1:raise Blocked('one explicit direct/inverse route required; no guessed multihop')
        q=matches[0];b,a=positive(q.bid),positive(q.ask)
        if b>a or type(q.asof_ms) is not int or not 0<=now-q.asof_ms<=5000 or q.source!='FIXTURE_FX':raise Blocked('unverified/stale/crossed FX')
        # Reserves use liability-side conversion; receipts use liquidation side.
        liability=value<0 or reserve
        value=value*(a if liability else b) if q.base==source else value/(b if liability else a)
    rounding=ROUND_CEILING if reserve else ROUND_FLOOR
    return (value/unit).to_integral_value(rounding=rounding)*unit


@dataclass(frozen=True)
class Spec:
    symbol:str='TESTCFD'
    pnl_currency:str='USD'
    margin_currency:str='USD'
    contract_size:str='100'
    tick_size:str='0.01'
    leverage:int=10
    margin_mode:str='NOTIONAL_LEVERAGE'
    initial_per_lot:str='10'
    maintenance_per_lot:str='5'
    synthetic:bool=True

    def validate(self):
        if self.symbol!='TESTCFD' or self.synthetic is not True:raise Blocked('synthetic contract only')
        currency(self.pnl_currency);currency(self.margin_currency)
        for x in (self.contract_size,self.tick_size,self.initial_per_lot,self.maintenance_per_lot):positive(x)
        if decimal(self.maintenance_per_lot)>decimal(self.initial_per_lot):raise Blocked('maintenance exceeds initial fixture specification')
        if type(self.leverage) is not int or not 1<=self.leverage<=500 or self.margin_mode not in ('NOTIONAL_LEVERAGE','FIXED_PER_LOT'):raise Blocked('calculation mode/leverage')
        if self.margin_mode=='NOTIONAL_LEVERAGE' and self.margin_currency!=self.pnl_currency:raise Blocked('notional currency must be explicit quote/PnL currency')


def lots(qty):
    q=positive(qty);p=Policy()
    if not decimal(p.min_lot)<=q<=decimal(p.max_lot) or q%decimal(p.lot_step):raise Blocked('fixture lot limits')
    return q


def margin(spec,qty,price,account_currency,quotes,now,*,maintenance=False):
    spec.validate();q=lots(qty);p=positive(price)
    if type(maintenance) is not bool or p%positive(spec.tick_size):raise Blocked('price grid/maintenance flag')
    raw=q*positive(spec.maintenance_per_lot if maintenance else spec.initial_per_lot) if spec.margin_mode=='FIXED_PER_LOT' else q*positive(spec.contract_size)*p/spec.leverage
    return convert(raw,spec.margin_currency,account_currency,quotes,now,reserve=True)


def margin_budget(required,equity,used,reserved,*,stress='1'):
    req=nonnegative(required);eq=nonnegative(equity);u=nonnegative(used);r=nonnegative(reserved);s=positive(stress)
    if s<1:raise Blocked('margin stress cannot reduce reserve')
    available=eq-u-r
    return {'fixture_budget_sufficient':available>=req*s and available>=0,'free_margin':str(available),'stressed_requirement':str(req*s),
            'execution_authority':False,'broker_margin_verified':False}


def pnl(spec,qty,side,entry,exit,account_currency,quotes,now,*,commission='0'):
    spec.validate();q=lots(qty)
    if type(side) is not int or side not in (-1,1):raise Blocked('side')
    a,b=positive(entry),positive(exit)
    if a%positive(spec.tick_size) or b%positive(spec.tick_size):raise Blocked('price grid')
    raw=side*(b-a)*positive(spec.contract_size)*q-nonnegative(commission)
    return convert(raw,spec.pnl_currency,account_currency,quotes,now)
