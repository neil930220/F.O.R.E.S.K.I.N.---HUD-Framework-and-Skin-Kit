"""limb_test (O.V.U.M. 0.61) - the HEALTH limb pick for the Doctor's Bag (Aid Addon) and, without Aid Addon, for the
game's own one-limb treatment (HlLs.gek; OVUM.dll's OVUM:Limb played by a fake that follows the game's records: the
Stimpak's Value-and-Parts effect outside Hardcore, the Doctor's Bag's Limb-Condition effects in Hardcore only). The real HlHit / HlHov / HlClick / HlUse / HlFill-free path / HlBag / HlLimb scripts run in
gekplay on the real built tree, with the game's commands played by a small fake (MenuMode, GetAV, EquipItem, the
message box). Snd.gek / Open.gek are stubs (Open 0 = panel shut, the pick let go as Open.gek does)."""
import sys, os, tempfile
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import gekplay, lookenv
for k,n in (('IsModLoaded',1),('GetPlayerControlsDisabled',0),('Sv_Find',2),('PlayerRef.GetAV',1),('PlayerRef.GetItemCount',1),('MenuMode',0),('MenuModeN',1),('PlayerRef.GetPermAV',1),('Player.IsHardcore',0),('DispatchEventAlt',1)):
    gekplay.FIXED[k]=n
class G(gekplay.Player):
    def __init__(s,*a,**k):
        super().__init__(*a,**k); s.aid=1; s.menu=0; s.box=None; s.ctl=0; s.av={'perceptioncondition':100,'endurancecondition':100,'leftattackcondition':40,'rightattackcondition':100,'leftmobilitycondition':100,'rightmobilitycondition':70,'health':300}
        s.bags=3; s.clicked=[]; s.tiled=[]; s.equips=0; s.t=0.0
        s.stims=4; s.used=[]; s.hook=True; s.arm=None; s.hits=0; s.lsops=[]
        s.events['OVUM:Limb']=s.limb
    # OVUM.dll OVUM:Limb (limbpick.h LpOp) as the game's records make it: may the item take a picked limb now
    def takes(s,item): return s.hook and ((item==1 and HC==0) or (item==2 and HC==1))
    def limb(s,_):
        op=int(s.get(P+'_lsq')); it=int(s.get(P+'_lsi')); av=int(s.get(P+'_lsav')); s.lsops.append(op); s.set(P+'_lsq',0)
        if op==1: r=1 if s.takes(it) else 0
        elif op==2:
            s.arm=None
            r=1 if s.hook and it in (1,2) and 25<=av<=30 else 0
            if r: s.arm=(it,av); s.hits=0
        elif op==3: r=s.hits if s.arm else 0; s.arm=None
        else: r=0
        s.set(P+'_lsr',r)
    def command(s,name,args,fr,where):
        n=name.lower(); ev=lambda a:s.eval(a,fr,where)
        if n=='playerref.equipitem':
            it=2 if ev(args[0])=='form:bag' else 1; s.equips+=1; s.used.append(it)
            if it==2: s.bags-=1
            else: s.stims-=1
            # the game: the item's effect asks GetStatusResult - the armed limb when armed for this item, else spread
            if s.arm and s.arm[0]==it and s.takes(it):
                s.hits+=1; k=AVN[s.arm[1]-25]; s.av[k]=min(100,s.av[k]+(45 if it==2 else 30))
            return
        if n=='clickmenubutton': s.clicked.append(ev(args[0])); return
        if n=='clickmenutile': s.tiled.append(ev(args[0])); return
        return super().command(name,args,fr,where)
    def eval(s,e,fr,where):
        if e[0]=='var' and e[1].lower() not in fr['env']:
            nm=e[1]
            if nm=='NVDoctorBag': return 'form:bag'
            if nm=='Stimpak': return 'form:stim'
            if nm.lower() in s.av: return nm.lower()
        if e[0]=='cmd':
            nm,args=e[1],e[2]; ev=lambda a:s.eval(a,fr,where)
            if nm=='IsModLoaded': return float(s.aid)
            if nm=='GetPlayerControlsDisabled': return float(s.ctl)
            if nm=='Sv_Find': a,b=ev(args[0]),ev(args[1]); return float(b.lower().find(a.lower()))
            if nm=='PlayerRef.GetAV': return float(s.av[ev(args[0])])
            if nm=='PlayerRef.GetPermAV': return 300.0 if ev(args[0])=='health' else 100.0
            if nm=='Player.IsHardcore': return float(HC)
            if nm=='PlayerRef.GetItemCount': return float(s.bags if ev(args[0])=='form:bag' else s.stims)
            if nm=='MenuMode': return 1.0 if s.menu else 0.0
            if nm=='MenuModeN': return 1.0 if s.menu==int(ev(args[0])) else 0.0
            if nm=='GetTimePlayed': return s.t
            if nm=='GetUIString' and s.box is not None:
                p=ev(args[0])
                if p.startswith('MessageMenu/'):
                    return s.box.get(p.split('MM_MainRect/')[1],'')
        return super().eval(e,fr,where)
env=lookenv.Env(None)
# MenuMode with a number: the same script, only that token spelt MenuModeN for the parser (one fixed arity per name)
import shutil, re
ST=tempfile.mkdtemp(prefix='limb_test'); os.makedirs(os.path.join(ST,'OVUM'))
open(os.path.join(ST,'OVUM','Snd.gek'),'w').write('Int iHSFOvK\nBegin Function { iHSFOvK }\n\tLet iHSFOvK := iHSFOvK\nEnd\n')
open(os.path.join(ST,'OVUM','Open.gek'),'w').write('Int iHSFOvOn\nBegin Function { iHSFOvOn }\n\tSetUIFloat "HUDMainMenu/HSF_Root/OVUM/_on" iHSFOvOn\n\tSetUIFloat "HUDMainMenu/HSF_Root/OVUM/P/H/_lp" 0\nEnd\n')
src=os.path.join(lookenv.REPO,'ovum','NVSE','user_defined_functions','OVUM')
for f in ('HlBag.gek','Tick.gek'):
    t=open(os.path.join(src,f),encoding='cp1252').read()
    open(os.path.join(ST,'OVUM',f),'w',encoding='cp1252').write(re.sub(r'MenuMode (\d)',r'MenuModeN \1',t))
def fresh():
    g=G([ST]+env.udf_dirs, env.ini_dirs, exists=['textures\\fonts\\FORESKIN_Bender.fnt','nvse\\plugins\\xfonts\\FORESKIN_EFT.txt','textures\\fonts\\FORESKIN_Bender_Bold.fnt'])
    g.run('OVUM\\Build.gek'); g.run('OVUM\\HlBuild.gek')
    g.run('OVUM\\HlLook.gek') if g.ui.tile('HUDMainMenu/HSF_Root/OVUM/P/H/L0') is None else None
    g.set=lambda p,v: g.command('SetUIFloat',[('lit',p),('lit',v)],{'env':{}},'t')
    g.get=lambda p: g.eval(('cmd','GetUIFloat',[('lit',p)]),{'env':{}},'t')
    g.set('HUDMainMenu/HSF_Root/OVUM/P/H/_on',1); g.set('HUDMainMenu/HSF_Root/OVUM/_on',1); g.set('HUDMainMenu/HSF_Root/OVUM/_lg',1)
    return g
P='HUDMainMenu/HSF_Root/OVUM/'; H=P+'P/H/'
AVN=['perceptioncondition','endurancecondition','leftattackcondition','rightattackcondition','leftmobilitycondition','rightmobilitycondition']
fails=[]
def ok(c,m):
    m='[Hardcore %d] %s'%(HC,m); print(('ok   ' if c else 'FAIL ')+m); c or fails.append(m)
for HC in (0,1):
    g=fresh()
    def mid(t): x=g.get(H+t+'/x'); y=g.get(H+t+'/y'); return x+g.get(H+t+'/_hw')/2, y+g.get(H+t+'/_hh')/2
    # 1. hit areas: each row and each figure zone gives 310 + limb; the buttons keep 300 / 301
    for i in range(6):
        ok(g.run('OVUM\\HlHit.gek',mid('L%d'%i))==310+i, 'row L%d -> %d'%(i,310+i))
        ok(g.run('OVUM\\HlHit.gek',mid('Z%d'%i))==310+i, 'figure area Z%d -> %d'%(i,310+i))
    ok(g.run('OVUM\\HlHit.gek',mid('Bd'))==301,'bag button still 301')
    ok(g.run('OVUM\\HlHit.gek',(5,5))==-1,'nothing at 5,5')
    g.aid=0; g.hook=False; ok(g.run('OVUM\\HlHit.gek',mid('L2'))==-1,'without Aid Addon, OVUM.dll\'s check refused: the rows take no click')
    g.hook=True; ok(g.run('OVUM\\HlHit.gek',mid('L2'))==312 and g.run('OVUM\\HlHit.gek',mid('Z5'))==315,'without Aid Addon, the calls patched: rows and figure take the click'); g.aid=1
    ok(4 not in g.lsops and g.run('OVUM\\HlLs.gek',(1,1,0))==0 and g.run('OVUM\\HlLs.gek',(1,2,0))==0,'with Aid Addon HlLs op 1 says no for both items')
    # 2. hover lights the row
    g.run('OVUM\\HlHov.gek',(312,)); ok(g.get(H+'L2/_hov')==1 and g.get(H+'L3/_hov')==0,'hover 312 lights L2 only')
    # 3. pick / pick again / other  (HlClick calls HlFill: run the real one? it needs more of the game - check _lp only)
    g.scripts['ovum\\hlfill.gek']=gekplay.Script('fill','Begin Function {}\nEnd\n')
    g.run('OVUM\\HlClick.gek',(312,)); ok(g.get(H+'_lp')==3,'click 312 picks left arm (_lp 3)')
    g.run('OVUM\\HlClick.gek',(315,)); ok(g.get(H+'_lp')==6,'click 315 changes to right leg (_lp 6)')
    g.run('OVUM\\HlClick.gek',(315,)); ok(g.get(H+'_lp')==0,'click 315 again lets it go')
    # 4. bag with a full limb picked: refused, nothing pending, panel open
    g.run('OVUM\\HlClick.gek',(310,)); g.run('OVUM\\HlClick.gek',(301,))
    ok(g.get(P+'_bgs')==0 and g.get(P+'_on')==1 and g.equips==0,'head (100) picked: bag refused, panel stays')
    # 5. bag with left arm (40) picked: panel shut, pick let go, then the use, our box answered with Left Arm
    g.run('OVUM\\HlClick.gek',(312,)); g.run('OVUM\\HlClick.gek',(301,))
    ok(g.get(P+'_bgs')==1 and g.get(P+'_bgl')==3 and g.get(P+'_on')==0 and g.get(H+'_lp')==0,'left arm: pending step 1, panel shut, pick let go')
    g.ctl=1; g.t=100; g.run('OVUM\\HlBag.gek',(2,)); ok(g.equips==0,'controls still off: not used yet')
    g.ctl=0; g.t=200; g.run('OVUM\\HlBag.gek',(2,)); ok(g.equips==1 and g.get(P+'_bgs')==2,'used once the controls are back')
    g.menu=1001; g.box={'MM_Title/string':"Doctor's Bag"}
    names=['Head:100','Chest:100','Left Arm:40','Right Arm:100','Left Leg:100','Right Leg:70','Cancel']
    # 0.62.2: as the game holds them (run 01-01 18:11): MM_Button:0 = Cancel .. :6 = Head
    for i,t in enumerate(reversed(names)): g.box['MM_ButtonList/MM_Button:%d/ListItemText/string'%i]=t
    g.t=400; g.run('OVUM\\HlBag.gek',(2,))
    ok(g.clicked==['MessageMenu/NOGLOW_BRANCH/MM_MainRect/MM_ButtonList/MM_Button:4'],'0.62.2: the game\'s order Cancel first: Left Arm:40 at MM_Button:4 clicked: %s'%g.clicked)
    ok(g.get(P+'_bgs')==104 and any('order 2' in l for l in g.log),'after the click 100 + button, the click is checked 0.5 s later, order 2 logged')
    g.menu=0; g.t=950; g.run('OVUM\\HlBag.gek',(2,)); ok(g.get(P+'_bgs')==3 and g.tiled==[] and any('after click 1' in l and 'the box 0' in l for l in g.log),'box gone after ClickMenuButton: no second way, step 3, logged')
    g.av['leftattackcondition']=90; g.t=7000; g.run('OVUM\\HlBag.gek',(2,))
    ok(g.get(P+'_bgs')==0,'done after the heal')
    ok(any('limb 3' in l and '40 -> 90' in l and 'bags 3 -> 2' in l for l in g.log),'log line: %s'%[l for l in g.log if 'limb 3 (' in l])
    # 6. another box (wrong buttons) is left alone
    g=fresh(); g.scripts['ovum\\hlfill.gek']=gekplay.Script('fill','Begin Function {}\nEnd\n')
    g.run('OVUM\\HlClick.gek',(315,)); g.run('OVUM\\HlClick.gek',(301,)); g.t=10; g.run('OVUM\\HlBag.gek',(2,))
    g.menu=1001; g.box={'MM_Title/string':'Quest','MM_ButtonList/MM_Button:0/ListItemText/string':'Ok'}
    g.t=50; g.run('OVUM\\HlBag.gek',(2,)); ok(g.clicked==[] and g.get(P+'_bgs')==2,'0.62.1: other box: nothing clicked, read again next frame')
    g.t=3100; g.run('OVUM\\HlBag.gek',(2,)); ok(g.clicked==[] and g.get(P+'_bgs')==3,'other box after 3 s: nothing clicked, step 3')
    ok(any('ours 0, 1 buttons (7 wanted), order 0' in l for l in g.log) and any('title [Quest]' in l and '0 [Ok]' in l for l in g.log),'0.62.1: the texts read are in the log: %s'%[l for l in g.log if 'title [' in l])
    # 6b. the box fills over frames (the title and the last buttons later): found by words once all seven are there
    g=fresh(); g.scripts['ovum\\hlfill.gek']=gekplay.Script('fill','Begin Function {}\nEnd\n')
    g.av['rightattackcondition']=40
    g.run('OVUM\\HlClick.gek',(313,)); g.run('OVUM\\HlClick.gek',(301,)); g.t=10; g.run('OVUM\\HlBag.gek',(2,))
    # 0.62.2: seven and nothing else - an eighth button beside them: not ours
    g.menu=1001; g.box={'MM_Title/string':"Doctor's Bag",'MM_ButtonList/MM_Button:0/ListItemText/string':'Ok'}
    for i,t in enumerate(names): g.box['MM_ButtonList/MM_Button:%d/ListItemText/string'%(i+1)]=t
    g.t=20; g.run('OVUM\\HlBag.gek',(2,)); ok(g.clicked==[] and g.get(P+'_bgs')==2,'0.62.2: an eighth button beside the seven: nothing clicked')
    g.box={}
    for i,t in enumerate(names[:4]): g.box['MM_ButtonList/MM_Button:%d/ListItemText/string'%i]=t
    g.t=30; g.run('OVUM\\HlBag.gek',(2,)); ok(g.clicked==[] and g.get(P+'_bgs')==2,'half filled, no title: nothing clicked yet')
    g.box['MM_Title/string']="Doctor's Bag"
    for i,t in enumerate(names): g.box['MM_ButtonList/MM_Button:%d/ListItemText/string'%i]=t
    g.t=60; g.run('OVUM\\HlBag.gek',(2,)); ok(g.clicked==['MessageMenu/NOGLOW_BRANCH/MM_MainRect/MM_ButtonList/MM_Button:3'] and any('order 1' in l for l in g.log),'filled, Head first: Right Arm found at MM_Button:3 and clicked: %s'%g.clicked)
    # 6c. 0.62.1: the box still there 0.5 s after ClickMenuButton: ClickMenuTile on the same button, then left to the player
    g.t=600; g.run('OVUM\\HlBag.gek',(2,)); ok(g.tiled==['MessageMenu/NOGLOW_BRANCH/MM_MainRect/MM_ButtonList/MM_Button:3'] and g.get(P+'_bgs')==203,'still open: ClickMenuTile on MM_Button:3: %s'%g.tiled)
    g.t=1200; g.run('OVUM\\HlBag.gek',(2,)); ok(g.get(P+'_bgs')==3 and len(g.tiled)==1 and any('after click 2' in l and 'the box 1' in l for l in g.log),'still open after both: logged, left to the player, step 3')
    # 7. no box within 3 s (combat): nothing clicked, ends
    g=fresh(); g.scripts['ovum\\hlfill.gek']=gekplay.Script('fill','Begin Function {}\nEnd\n')
    g.run('OVUM\\HlClick.gek',(312,)); g.run('OVUM\\HlClick.gek',(301,)); g.t=10; g.run('OVUM\\HlBag.gek',(2,))
    g.t=3500; g.run('OVUM\\HlBag.gek',(2,)); ok(g.clicked==[] and g.get(P+'_bgs')==3,'no box in 3 s: step 3, nothing clicked')
    # 8. nothing picked: closes, uses, never clicks
    g=fresh(); g.scripts['ovum\\hlfill.gek']=gekplay.Script('fill','Begin Function {}\nEnd\n')
    g.run('OVUM\\HlClick.gek',(301,)); ok(g.get(P+'_on')==0 and g.get(P+'_bgs')==1,'nothing picked: panel shut, pending')
    g.t=10; g.run('OVUM\\HlBag.gek',(2,)); g.menu=1001; g.box={'MM_Title/string':"Doctor's Bag"}
    for i,t in enumerate(names): g.box['MM_ButtonList/MM_Button:%d/ListItemText/string'%i]=t
    g.t=20; g.run('OVUM\\HlBag.gek',(2,)); g.t=30; g.run('OVUM\\HlBag.gek',(2,)); ok(g.equips==1 and g.clicked==[],'nothing picked: used, box left to the player')
    # 9. no Aid Addon: the bag button as 0.60.1 (HlUse 11, no pending)
    g=fresh(); g.scripts['ovum\\hlfill.gek']=gekplay.Script('fill','Begin Function {}\nEnd\n'); g.aid=0; g.run('OVUM\\HlClick.gek',(301,)); ok(g.get(P+'_bgs')==0 and g.equips==1 and g.get(P+'_on')==1 and g.arm is None,'no Aid Addon, nothing picked: used at once by HlUse as 0.60.1, nothing armed, panel stays')
    # 10. Aid Addon loaded: a picked limb never arms the game's path, the Stimpak as before
    g=fresh(); g.scripts['ovum\\hlfill.gek']=gekplay.Script('fill','Begin Function {}\nEnd\n')
    g.run('OVUM\\HlClick.gek',(312,)); g.run('OVUM\\HlClick.gek',(300,))
    ok(2 not in g.lsops and g.arm is None,'Aid Addon: Stimpak with a pick arms nothing (%s)'%g.lsops)
    # 11. without Aid Addon, the game's one-limb treatment
    def nofill():
        g=fresh(); g.scripts['ovum\\hlfill.gek']=gekplay.Script('fill','Begin Function {}\nEnd\n'); g.aid=0; return g
    def tick(g,n):
        for _ in range(n):
            if g.get(P+'_lsw')>0: g.run('OVUM\\HlLs.gek',(4,0,0))
    # 11a. bag, left arm (40) picked
    g=nofill(); g.run('OVUM\\HlClick.gek',(312,)); g.run('OVUM\\HlClick.gek',(301,))
    if HC==1:
        ok(g.used==[2] and g.hits==1 and g.av['leftattackcondition']==85 and g.get(P+'_on')==1 and g.get(P+'_bgs')==0,'bag + left arm: only that limb (40 -> 85), panel stays, no Aid Addon step')
        ok(g.get(P+'_lsw')==20 and g.arm==(2,27),'armed for actor value 27, 20 frames')
        tick(g,19); ok(g.arm is not None,'still armed after 19 frames')
        tick(g,1); ok(g.arm is None and g.get(P+'_lsw')==0,'cleared at frame 20')
        ok(any('item 2' in l and 'limb 3' in l and '40 -> 85' in l and '1 effect' in l and 'items 3 -> 2' in l for l in g.log),'log line: %s'%[l for l in g.log if 'limb use' in l])
    else:
        ok(g.used==[2] and g.arm is None and 2 not in g.lsops,'bag outside Hardcore: whole body as 0.60.1, nothing armed')
    # 11b. Stimpak, left arm (40) picked, HP full
    g=nofill(); g.run('OVUM\\HlClick.gek',(312,)); g.run('OVUM\\HlClick.gek',(300,))
    if HC==0:
        ok(g.used==[1] and g.hits==1 and g.av['leftattackcondition']==70 and g.arm==(1,27),'Stimpak + left arm: to that limb (40 -> 70)')
        g.run('OVUM\\HlLs.gek',(3,0,0)); ok(g.arm is None and any('item 1' in l and '40 -> 70' in l for l in g.log),'clear by op 3 (the close): log line')
    else:
        ok(g.used==[] and g.arm is None,'Stimpak in Hardcore, HP full: refused as before, nothing armed')
    # 11c. picked limb full (head 100)
    g=nofill(); g.run('OVUM\\HlClick.gek',(310,)); g.run('OVUM\\HlClick.gek',(301,))
    if HC==1: ok(g.used==[] and g.arm is None,'bag + full head: refused, nothing used')
    else: ok(g.used==[2] and g.arm is None,'bag + full head outside Hardcore: whole body (other limbs hurt), nothing armed')
    g=nofill(); g.run('OVUM\\HlClick.gek',(310,)); g.run('OVUM\\HlClick.gek',(300,))
    ok(g.used==[] and g.arm is None,'Stimpak + full head, HP full: refused, nothing used')
    # 11d. HP down, Stimpak with a full limb picked: HP counts (the game's check), armed outside Hardcore only
    g=nofill(); g.av['health']=200; g.run('OVUM\\HlClick.gek',(310,)); g.run('OVUM\\HlClick.gek',(300,))
    ok(g.used==[1] and (g.arm==(1,25) if HC==0 else g.arm is None),'Stimpak, HP down, head picked: used, armed %s'%(g.arm,))
    # 11e. OVUM.dll's check refused: nothing armed, the rows take no click, the bag as 0.60.1
    g=nofill(); g.hook=False
    ok(g.run('OVUM\\HlLs.gek',(1,1,0))==0 and g.run('OVUM\\HlLs.gek',(1,2,0))==0,'refused: HlLs op 1 says no')
    g.set(H+'_lp',3); g.run('OVUM\\HlClick.gek',(301,)); ok(g.used==[2] and g.arm is None,'refused, a stale pick: the bag as 0.60.1')
    # 11f. none carried: nothing armed
    g=nofill(); g.bags=0; g.run('OVUM\\HlClick.gek',(312,)); g.run('OVUM\\HlClick.gek',(301,)); ok(g.used==[] and g.arm is None,'no bag carried: nothing armed')
print('lost writes:',g.lost[:5]); print('limb_test: %d failed' % len(fails)); sys.exit(1 if fails else 0)
