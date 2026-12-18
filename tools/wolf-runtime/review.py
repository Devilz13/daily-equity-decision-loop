"""Read-only sample analysis. No strategy is altered or promoted by this module."""
import statistics
def review(events,wolf):
    samples=[e["details"] for e in events if e["wolf"]==wolf and e["kind"]=="FILL" and e["details"].get("side")=="SELL" and "pnl" in e["details"]]
    pnl=[x["pnl"] for x in samples]
    critic={"sample":len(pnl),"win_rate":round(sum(x>0 for x in pnl)/len(pnl),4) if pnl else None,"net_expectancy":round(statistics.mean(pnl),2) if pnl else None,"total_net":round(sum(pnl),2)}
    candidate={"status":"Collect only","reason":"Minimum 30 closed trades; no strategy mutation"}
    validator={"status":"Insufficient evidence","promotion_allowed":False}
    if len(samples)<30:return critic,candidate,validator
    # Predeclared shadow hypotheses; fit using earliest 70%, test once on remaining 30%.
    train_n=int(len(samples)*.7);train=samples[:train_n];test=samples[train_n:]
    filters=[("volume_ratio>=2",lambda x:x.get("entry_features",{}).get("volume_to_prior_20d_mean",0)>=2),("volume_ratio>=3",lambda x:x.get("entry_features",{}).get("volume_to_prior_20d_mean",0)>=3)]
    def metrics(items,pred):
        selected=[x["pnl"] for x in items if pred(x)]
        return (len(selected),round(sum(selected)/len(selected),2) if selected else None)
    ranked=[]
    for name,pred in filters:
        n,avg=metrics(train,pred)
        if n>=10 and avg is not None:ranked.append((avg,name,pred,n))
    if not ranked:
        candidate={"status":"Rejected","reason":"Insufficient training subset"};return critic,candidate,validator
    avg,name,pred,n=max(ranked,key=lambda x:x[0]);candidate={"status":"Shadow hypothesis","filter":name,"train_count":n,"train_expectancy":avg}
    n2,avg2=metrics(test,pred);baseline=statistics.mean(x["pnl"] for x in test)
    validator={"status":"Shadow result; independent holdout and cost stress still required","test_count":n2,"test_expectancy":avg2,"baseline_expectancy":round(baseline,2),"promotion_allowed":False}
    return critic,candidate,validator
