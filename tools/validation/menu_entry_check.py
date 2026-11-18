#!/usr/bin/env python3
"""Judge the result files of menu_entry_probe.py (UI sprint 2, package 04).

    menu_entry_check.py <evidence dir> <tag> <size>            assert the expectations of the finished menu; exit 1 on a failure
    menu_entry_check.py --compare <dir before> <dir after> <size>   print the facts of both runs side by side (markdown), no judgement

A case whose file is missing is reported as NOT RUN, never as passed.
"""
import json,sys
from pathlib import Path

CORE=["play","championship","career","coop_lobby","settings","credits","quit"]
def load(directory,tag,size,case):
    path=Path(directory)/("%s__%s__%s.json"%(tag,size,case))
    return json.loads(path.read_text()) if path.is_file() else None

def expectations(directory,tag,size):
    """[(name, passed or None for NOT RUN, detail)]"""
    out=[]
    def add(name,ok,detail=""): out.append((name,ok,detail))
    f=load(directory,tag,size,"fresh")
    if f is None: add("fresh profile cases",None,"no result file")
    else:
        add("seven core rows, no Continue",f.get("actions")==CORE,str(f.get("actions")))
        add("default focus on row 1",f.get("default_focus")==1,str(f.get("default_focus")))
        h=f.get("hover_row4",{})
        add("pointer over row 4 focuses it",h.get("moved") is True,str(h))
        add("hover only moves the focus (no screen change, no click)",h.get("state_changed") is False and h.get("click_events")==0,str(h))
        k=f.get("keyboard_after_hover",{})
        add("keyboard moves one row after the pointer; a resting pointer keeps the focus",k.get("one_row_up") is True and k.get("after_rest")==k.get("after_up"),str(k))
        add("pointer motion hands the focus back to its row",f.get("pointer_moves_again")==4,str(f.get("pointer_moves_again")))
        c=f.get("click_settings",{})
        add("a click still opens SETTINGS (one screen change)",c.get("opened") is True and c.get("state_changes")==1,str(c))
        add("focus returns to SETTINGS after the click",f.get("focus_after_click_return")==5,str(f.get("focus_after_click_return")))
        y=f.get("cycles",{})
        # A cycle in which a pointer other than the probe's moved the focus by hover (SHELL_HOVER ... -> n in the log) is left out, and said so.
        add("ten open/close cycles: same row each time (at least eight undisturbed), one node count, no engine error",
            y.get("all_returned_to_credits") is True and len(y.get("disturbed_by_pointer",[]))<=2 and len(y.get("node_counts",[]))==1 and y.get("errors") is False,str(y))
        m=f.get("confirm_mash",{})
        add("six Confirms inside the leave cause exactly one screen change",m.get("new_states")==["SETTINGS"],str(m))
        add("no engine error (fresh)",f.get("errors") is False and not f.get("engine_errors"),str(f.get("engine_errors")))
    s=load(directory,tag,size,"series")
    if s is None: add("running series case",None,"no result file")
    else:
        acts=s.get("actions") or []
        add("a resumable series is the first row, focused",acts[:1]==["champ_resume:metal"] and acts[1:]==CORE and s.get("default_focus")==1,str(acts))
        r=s.get("confirm_to_race_loading",{})
        add("one Confirm reaches the race loading screen",r.get("inputs")==1 and r.get("seconds") is not None and r["seconds"]<1.0,str(r))
    for case in ("roster","tracks"):
        r=load(directory,tag,size,case)
        if r is None: add(case+" series case",None,"no result file");continue
        add(case+": a series the flow would refuse is not offered",r.get("actions")==CORE and r.get("default_focus")==1,str(r.get("actions")))
        add(case+": the first row works (QUICK RACE opens the track screen)",(r.get("first_row_confirm") or {}).get("new_states")==["TRACK_SELECT"],str(r.get("first_row_confirm")))
        add(case+": the hub still explains the refusal and stays",(r.get("hub_confirm") or {}).get("state_after")=="CHAMPIONSHIP_SETUP",str(r.get("hub_confirm")))
    r=load(directory,tag,size,"savefail")
    if r is None: add("save failure case",None,"no result file")
    else:
        add("save failure: CONTINUE is offered and refused, the menu stays",(r.get("first_row_confirm") or {}).get("stayed_on_menu") is True,str(r.get("first_row_confirm")))
        add("save failure: the menu takes input again",(r.get("input_after_refusal") or {}).get("moved") is True,str(r.get("input_after_refusal")))
        add("save failure: the flow's own message is shown in the banner",any("Saving unavailable" in n for n in r.get("notice") or []),str(r.get("notice")))
    q=load(directory,tag,size,"quit")
    if q is None: add("QUIT question",None,"no result file")
    else:
        e=q.get("enter_on_quit",{})
        add("Enter on QUIT opens the question (engine alive, NO focused), it does not exit",e.get("alive") is True and e.get("dialog_shown") is True and e.get("default_is_no") is True,str(e))
        e=q.get("stray_enter_closes",{})
        add("a second Enter (on NO) closes the question, focus back on QUIT, engine alive",e.get("alive") is True and e.get("list_back") is True and e.get("on_quit_row") is True,str(e))
        e=q.get("back_closes",{})
        add("Back closes the question, focus back on QUIT, engine alive",e.get("alive") is True and e.get("list_back") is True and e.get("on_quit_row") is True,str(e))
        e=q.get("pointer_in_question",{})
        add("pointer over YES focuses YES without choosing it, over NO focuses NO",e.get("over_yes_focus")==2 and e.get("alive_over_yes") is True and e.get("over_no_focus")==1,str(e))
        e=q.get("yes_quits",{})
        add("only YES ends the engine",e.get("exited") is True,str(e))
    for flag in ("assists","pause"):
        h=load(directory,tag,size,"hover-"+flag)
        if h is None: add("pointer focus on "+flag.upper(),None,"no result file");continue
        e=h.get("hover_"+flag,{})
        add("pointer focuses a button on "+e.get("screen",flag.upper())+" without choosing it",e.get("moved") is True and (e.get("hover_events") or 0)>=1 and e.get("state_changed") is False,str(e))
    for flag in ("track_select","settings"):
        h=load(directory,tag,size,"hover-"+flag)
        if h is None: add("a screen off the list ignores the pointer: "+flag.upper(),None,"no result file");continue
        e=h.get("hover_"+flag,{})
        add("a screen off the list ignores the pointer: "+e.get("screen",flag.upper()),e.get("moved") is False and e.get("focus_after")==e.get("focus_before") and e.get("hover_events")==0 and e.get("state_changed") is False,str(e))
    n=load(directory,tag,size,"timing");rd=load(directory,tag+"-reduced",size,"timing")
    if n is None or rd is None: add("leave timing",None,"no result file")
    else:
        add("leave timing, normal motion: about 0.23 s (no regression)",0.2<=n["median"]<=0.3,str(n["median"]))
        add("leave timing, REDUCED MOTION: shorter than half of normal",rd["median"]<n["median"]/2,"%s vs %s"%(rd["median"],n["median"]))
    return out

def compare(before,after,size):
    keys=[("fresh","default_focus"),("fresh","hover_row4"),("fresh","keyboard_after_hover"),("fresh","click_settings"),("fresh","cycles"),("fresh","confirm_mash"),
          ("series","actions"),("series","confirm_to_race_loading"),("roster","actions"),("roster","first_row_confirm"),("roster","input_after_refusal"),("roster","hub_confirm"),
          ("tracks","actions"),("tracks","first_row_confirm"),("quit","*enter on QUIT*"),("quit","yes_quits"),("hover-assists","hover_assists"),("hover-pause","hover_pause"),("hover-track_select","hover_track_select"),("hover-settings","hover_settings"),("savefail","first_row_confirm"),("savefail","input_after_refusal"),("timing","median")]
    print("| case | fact | before | after |\n|---|---|---|---|")
    for case,key in keys:
        b=load(before,"before",size,case);a=load(after,"after",size,case)
        if key=="*enter on QUIT*":    # the unchanged menu was measured by the case quit-old (it ends the engine), the new one by quit
            b=load(before,"before",size,"quit-old");bv=json.dumps(b.get("enter_on_quit_old")) if b else "not run";av=json.dumps(a.get("enter_on_quit")) if a else "not run"
        else:
            bv=json.dumps(b.get(key)) if b else "not run";av=json.dumps(a.get(key)) if a else "not run"
        print("| %s | %s | `%s` | `%s` |"%(case,key,bv,av))
    b=load(before,"before-reduced",size,"timing");a=load(after,"after-reduced",size,"timing")
    print("| timing-reduced | median | `%s` | `%s` |"%(b and b.get("median"),a and a.get("median")))

def main():
    if sys.argv[1]=="--compare":
        compare(sys.argv[2],sys.argv[3],sys.argv[4]);return 0
    directory,tag,size=sys.argv[1:4]
    failed=notrun=0
    for name,ok,detail in expectations(directory,tag,size):
        word="PASS" if ok else "NOT RUN" if ok is None else "FAIL"
        failed+=ok is False;notrun+=ok is None
        print("%-8s %s%s"%(word,name,"" if ok else "  <- "+detail))
    print("MENU ENTRY CHECK %s %s: %d failed, %d not run"%(tag,size,failed,notrun))
    return 1 if failed or notrun else 0
if __name__=="__main__":sys.exit(main())
