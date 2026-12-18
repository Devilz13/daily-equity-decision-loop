"""Fresh paper-only engine. No broker, API key, LLM, or live orders."""
import argparse, json, math, hashlib, os
from pathlib import Path
from datetime import datetime, timezone, timedelta
from decimal import Decimal, ROUND_UP
from zoneinfo import ZoneInfo
from review import review

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
STATE=ROOT/"content/wolves-runtime.json"
def read(p): return json.loads(p.read_text(encoding="utf-8-sig"))
CONFIG=read(HERE/"config.json"); RULES=read(HERE/"rules.json")
def now_iso(now): return now.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
def parse(t): return datetime.fromisoformat(t.replace("Z","+00:00"))
def digest(x): return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def money(x): return float(Decimal(str(x)).quantize(Decimal("0.01"),rounding=ROUND_UP))
def fee(qty,price,side):
    # Cost-model assumptions, not verified account-specific tariff. Conservative cents rounding.
    n=qty*price
    return money((0.99+0.003*qty+0.000046*qty+(max(.01,n*.0000206) if side=="SELL" else 0))*1.09)
def initial():
    return {"schema":1,"generation":CONFIG["generation"],"created_at":None,"updated_at":None,"last_local":None,"source":"not-started","coverage":{},"decisions":0,"events":[],"wolves":[{"wolf":r["wolf"],"name":r["name"],"rule_hash":digest(r),"cash":2000.0,"positions":{},"pending":None,"receivables":[],"fees":0.0,"closed_trades":0,"realized_pnl":0.0,"equity":2000.0,"peak":2000.0,"status":"Awaiting first scan","qualified":[],"missing":[],"evaluated":0,"critic":{},"evolver":{},"validator":{}} for r in RULES]}
def predicate(node,features):
    if isinstance(node,dict):
        vals=[predicate(x,features) for x in node["all"]]
        return all(p for p,_ in vals),sorted({v for _,m in vals for v in m})
    if node[0]=="any":
        vals=[predicate(x,features) for x in node[1]]
        return any(p for p,_ in vals),sorted({v for _,m in vals for v in m})
    key,op,expected=node
    if key not in features or features[key] is None:return False,[key]
    value=features[key]
    if type(expected) is bool and type(value) is not bool:return False,[key]
    if type(expected) is not bool and (type(value) not in (int,float) or not math.isfinite(value)):return False,[key]
    return {"=":lambda:value==expected,">":lambda:value>expected,">=":lambda:value>=expected,"<":lambda:value<expected,"<=":lambda:value<=expected}[op](),[]
def features(bars,sector=None):
    if len(bars)<201:return {}
    c=[x.get("adjusted_close",x["close"]) for x in bars]; h=[x["high"]*x.get("adjustment",1) for x in bars]; l=[x["low"]*x.get("adjustment",1) for x in bars]; v=[x["volume"] for x in bars]
    ranges=[max(h[-i-5:len(h)-i])-min(l[-i-5:len(l)-i]) for i in (10,5,0)]
    mean=lambda x:sum(x)/len(x)
    out={"close_above_sma50_above_sma200":c[-1]>mean(c[-50:])>mean(c[-200:]),"three_sequential_shrinking_5d_ranges":ranges[0]>ranges[1]>ranges[2],"close_above_prior_20d_high":c[-1]>max(h[-21:-1]),"volume_to_prior_20d_mean":v[-1]/mean(v[-21:-1]) if mean(v[-21:-1]) else 0,"break_above_prior_55d_high_pct":100*(c[-1]/max(h[-56:-1])-1),"drawdown_over_20d_pct":100*(1-c[-1]/max(c[-21:])),"three_rising_closes":c[-3]<c[-2]<c[-1],"close_below_sma50":c[-1]<mean(c[-50:])}
    if sector and len(sector)>=21 and sector[-1]["date"]==bars[-1]["date"] and sector[-21]["date"]==bars[-21]["date"]:out["sector_excess_return_20d_pp"]=100*(c[-1]/c[-21]-sector[-1].get("adjusted_close",sector[-1]["close"])/sector[-21].get("adjusted_close",sector[-21]["close"]))
    return out
def collect(at):
    import yfinance as yf
    import exchange_calendars as xc
    calendars={"US":xc.get_calendar("XNYS"),"SG":xc.get_calendar("XSES")}
    symbols=set(CONFIG["us_symbols"])|set(CONFIG["us_symbols"].values())|set(CONFIG["sg_symbols"])
    output={}; errors={}
    for sym in sorted(symbols):
        try:
            market="SG" if sym.endswith(".SI") else "US"; cal=calendars[market]
            frame=yf.Ticker(sym).history(period="2y",interval="1d",auto_adjust=False,actions=False,raise_errors=True)
            bars=[]
            for idx,row in frame.iterrows():
                day=idx.date().isoformat()
                if not cal.is_session(day) or cal.session_close(day).to_pydatetime()>at:continue
                vals={k:float(row[k.title()]) for k in ("open","high","low","close","volume")}
                if not all(math.isfinite(v) for v in vals.values()) or min(vals[k] for k in ("open","high","low","close"))<=0:continue
                adj=float(row["Adj Close"]);
                if not math.isfinite(adj) or adj<=0:continue
                bars.append({"date":day,**vals,"adjusted_close":adj,"adjustment":adj/vals["close"]})
            if not bars:raise ValueError("no completed session bars")
            output[sym]=bars
        except Exception as e:errors[sym]=type(e).__name__
    return output,errors,calendars
def append(s,w,kind,details,at):
    e={"sequence":len(s["events"])+1,"wolf":w["wolf"],"kind":kind,"at":now_iso(at),"rule_hash":w["rule_hash"],"details":details}
    e["previous"]=s["events"][-1]["hash"] if s["events"] else None;e["hash"]=digest(e);s["events"].append(e)
def check_state(s):
    if s["generation"]!=CONFIG["generation"]:raise ValueError("generation mismatch")
    prev=None
    for i,e in enumerate(s["events"],1):
        copy={k:v for k,v in e.items() if k!="hash"}
        if e["sequence"]!=i or e["previous"]!=prev or digest(copy)!=e["hash"]:raise ValueError("journal integrity failure")
        prev=e["hash"]
    if len(s["wolves"])!=13 or any(w["rule_hash"]!=digest(r) for w,r in zip(s["wolves"],RULES)):raise ValueError("strategy mutation")
def cycle(s,bars,errors,calendars,at,source):
    check_state(s); stamp=now_iso(at); cal=calendars["US"]
    # Last fully completed session; all price-based signals require that exact date.
    local_day=at.astimezone(ZoneInfo("America/New_York")).date().isoformat()
    session=cal.date_to_session(local_day,direction="previous")
    if cal.session_close(session).to_pydatetime()>at:session=cal.previous_session(session)
    current=str(session.date())
    next_session=cal.next_session(session)
    next_open=cal.session_open(next_session).to_pydatetime()
    # If next open is already past, do not create a retrospective order.
    fresh={k:v for k,v in bars.items() if v and v[-1]["date"]==current and k in CONFIG["us_symbols"]}
    signals={k:features(v,bars.get(CONFIG["us_symbols"][k])) for k,v in fresh.items()}
    for w,rule in zip(s["wolves"],RULES):
        pending=w["pending"]
        # Trader: execute only a previously journaled intent, after its session bar completes.
        if pending and pending["session"]<=current:
            sym=pending["symbol"]; data=bars.get(sym,[]); row=next((x for x in data if x["date"]==pending["session"]),None)
            if row and parse(pending["committed_at"])<cal.session_open(pending["session"]).to_pydatetime():
                side=pending["side"];price=round(row["open"]*(1+CONFIG["slippage_bps"]/10000*(1 if side=="BUY" else -1)),4); q=pending["qty"]; f=fee(q,price,side)
                # Risk: gap-up sizing may invalidate the order; never enlarge it.
                if side=="BUY" and q*price+f<=w["cash"] and sym not in w["positions"] and q*price+f<=w["equity"]*rule["position_cap"] and w["cash"]-q*price-f>=w["equity"]*rule["cash_reserve"]:
                    w["cash"]=round(w["cash"]-q*price-f,2);w["positions"][sym]={"qty":q,"cost":round(q*price+f,2),"entry":price,"breakout":pending.get("breakout"),"mark":price,"entry_features":pending.get("entry_features",{})};w["fees"]=round(w["fees"]+f,2);append(s,w,"FILL",{"symbol":sym,"side":side,"qty":q,"price":price,"fee":f,"session":pending["session"],"price_model":"completed-session open proxy plus slippage"},at)
                elif side=="SELL" and sym in w["positions"]:
                    p=w["positions"].pop(sym); net=round(q*price-f,2); pnl=round(net-p["cost"],2);w["realized_pnl"]=round(w["realized_pnl"]+pnl,2);w["closed_trades"]+=1;w["fees"]=round(w["fees"]+f,2); settle=str(cal.next_session(pending["session"]).date());w["receivables"].append({"amount":net,"session":settle});append(s,w,"FILL",{"symbol":sym,"side":side,"qty":q,"price":price,"fee":f,"pnl":pnl,"session":pending["session"],"settlement_session":settle,"entry_features":p.get("entry_features",{})},at)
                else:append(s,w,"REJECT",{"symbol":sym,"reason":"fill risk guard"},at)
            else:append(s,w,"EXPIRED",{"symbol":sym,"reason":"missing dated proxy or invalid chronology"},at)
            w["pending"]=None
        for rec in list(w["receivables"]):
            if rec["session"]<=current:w["cash"]=round(w["cash"]+rec["amount"],2);w["receivables"].remove(rec)
        marked=True
        for sym,p in w["positions"].items():
            if sym in fresh:p["mark"]=fresh[sym][-1]["close"]
            else:marked=False
        w["equity"]=round(w["cash"]+sum(x["amount"] for x in w["receivables"])+sum(p["qty"]*p["mark"] for p in w["positions"].values()),2);w["peak"]=max(w["peak"],w["equity"])
        # Scout: evaluate original frozen rule; record unavailable predicates rather than fabricating them.
        eligible=[]; missing=set()
        for sym,feat in signals.items():
            passed,gaps=predicate(rule["entry_predicate"],feat);missing.update(gaps)
            if passed:eligible.append(sym)
        w["qualified"]=sorted(eligible);w["missing"]=sorted(missing);w["evaluated"]=len(signals);w["status"]="Evidence incomplete" if missing or not signals else "Screened; no qualifying evidence" if not eligible else "Qualified paper research"
        # New intent only once per session and strictly before next open.
        if not w["pending"] and at<next_open and marked and w.get("last_decision")!=current:
            w["last_decision"]=current;s["decisions"]+=1
            dd=1-w["equity"]/w["peak"] if w["peak"] else 1
            side=None;sym=None
            for k,p in w["positions"].items():
                if k not in signals:continue
                close=fresh[k][-1]["close"]
                if (w["wolf"]=="W06" and (signals[k]["close_below_sma50"] or close<=p["entry"]*.92)) or (w["wolf"]=="W09" and (close<=p["entry"]*.90 or p["breakout"] and close<p["breakout"])):side="SELL";sym=k;break
            if not sym and dd<rule["drawdown_freeze"]:
                choices=[k for k in eligible if k not in w["positions"]]
                if choices:side="BUY";sym=sorted(choices)[0]
            if sym:
                price=fresh[sym][-1]["close"];budget=min(w["equity"]*rule["position_cap"],w["cash"]-w["equity"]*rule["cash_reserve"])
                q=w["positions"][sym]["qty"] if side=="SELL" else max(0,int(budget/(price*1.01)))
                while side=="BUY" and q and q*price+fee(q,price,side)>budget:q-=1
                if q>0:
                    order={"symbol":sym,"side":side,"qty":q,"session":str(next_session.date()),"committed_at":stamp,"entry_features":signals[sym],"breakout":max(x["high"] for x in fresh[sym][-56:-1]) if w["wolf"]=="W09" else None};w["pending"]=order;append(s,w,"INTENT",order,at)
            append(s,w,"DECISION",{"session":current,"qualified":w["qualified"],"missing":w["missing"],"evaluated":w["evaluated"],"features_digest":digest(signals),"status":w["status"]},at)
        # Critic / Evolver / Validator: independent observation, no live rule changes.
        critic,evolver,validator=review(s["events"],w["wolf"])
        w["critic"]={**critic,"closed_trades":w["closed_trades"],"fees":w["fees"],"drawdown_pct":round(100*(1-w["equity"]/w["peak"]),2),"marks_complete":marked}
        w["evolver"]=evolver
        w["validator"]={**validator,"rule_hash":w["rule_hash"]}
    s["created_at"]=s["created_at"] or stamp;s["updated_at"]=stamp;s["source"]=source
    if source=="thinkpad":s["last_local"]=stamp
    s["coverage"]={"us_completed_session":current,"us_fresh":len(fresh),"us_universe":len(CONFIG["us_symbols"]),"sg_bars_available":sum(k in bars for k in CONFIG["sg_symbols"]),"sg_trade_status":"SCAN_ONLY_NO_SGD_FUNDING","provider_errors":errors,"provider":"Yahoo daily bars, simulation proxy, not official fills","fee_profile":CONFIG["fee_profile"],"fee_notes":CONFIG["fee_notes"]}
    return s
def main():
    p=argparse.ArgumentParser();p.add_argument("--source",choices=["thinkpad","github"],required=True);args=p.parse_args()
    at=datetime.now(timezone.utc);s=read(STATE) if STATE.exists() else initial()
    if args.source=="github" and s.get("last_local") and at-parse(s["last_local"])<timedelta(minutes=CONFIG["local_heartbeat_minutes"]):print("ThinkPad heartbeat fresh; fallback skipped");return
    try:bars,errors,cal=collect(at);cycle(s,bars,errors,cal,at,args.source)
    except Exception as e:raise SystemExit(f"Cycle failed safely: {type(e).__name__}: {e}")
    tmp=STATE.with_suffix(".tmp");tmp.write_text(json.dumps(s,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8");os.replace(tmp,STATE)
if __name__=="__main__":main()
