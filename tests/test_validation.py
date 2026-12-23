import copy, importlib.util, json, math, sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/validation'))
spec=importlib.util.spec_from_file_location('validator',ROOT/'tools/validation/validate.py')
validator=importlib.util.module_from_spec(spec); spec.loader.exec_module(validator)
from generate import landmark_geometry, lua, geometry, route_geometry, route_walls
class ContentValidation(unittest.TestCase):
    def test_lua_asset_keys_are_quoted(self):
        encoded=lua({'metal-barrier-a':'prop.glb','end':{'speaker tower':3}})
        self.assertEqual(validator.run('local t='+encoded+'; assert(t["metal-barrier-a"]=="prop.glb" and t["end"]["speaker tower"]==3)'),0)
    def setUp(self):
        self.track=json.loads((ROOT/'game/worlds/metal/track.json').read_text())
        self.registry=json.loads((ROOT/'assets/licenses/registry.json').read_text())
    def test_good_content(self): self.assertEqual(validator.validate(self.track,self.registry),[])
    def test_reject_bad_track(self):
        cases=[('finish',None,'finish'),('checkpoints',[],'checkpoints'),('spawns',[],'spawns'),('points',[],'racing line'),('assets',['assets/processed/missing.glb'],'asset reference')]
        for key,value,message in cases:
            with self.subTest(key=key):
                track=copy.deepcopy(self.track); track[key]=value
                self.assertTrue(any(message in e for e in validator.validate(track,self.registry)))
    def test_order_duplicate_and_indices(self):
        self.track['checkpoints'][1]['order']=5
        self.track['boost_pads'][0]['id']=self.track['checkpoints'][0]['id']
        self.track['spawns'][0]['node']=999
        errors=validator.validate(self.track,self.registry)
        for message in ['checkpoint order','duplicate ID','invalid node']:
            self.assertTrue(any(message in e for e in errors))
    def test_license_and_source_mutation(self):
        self.registry['packs'][0]['license']='unknown'
        self.registry['packs'][0]['sha256']='changed'
        del self.registry['packs'][0]['creator']
        errors=validator.validate(self.track,self.registry)
        for message in ['license requires review','SOURCE ASSET MODIFIED','license metadata creator']:
            self.assertTrue(any(message in e for e in errors))

    def test_reject_bad_solo_route(self):
        solo=self.track['shortcuts'][0]
        past_gate=self.track['checkpoints'][solo['entry_gate']-1]['node']+3   # skips the mandatory gate
        cases=[('width',0,'route width'),('timeout',0,'route timeout'),
               ('exit_node',past_gate,'mandatory checkpoint'),('entry_gate',2,'gate interval'),
               ('points',[],'route geometry')]
        for key,value,message in cases:
            with self.subTest(key=key):
                track=copy.deepcopy(self.track); track['shortcuts'][0][key]=value
                self.assertTrue(any(message in e for e in validator.validate(track,self.registry)))

    def test_only_the_backstage_step_with_its_kicker_may_trade_distance_for_air(self):
        # Sprint 6 I01-T08: Backstage Step is 2 % shorter than the road and legal only because the step_kicker sits on it; the exception is this one route's (2026-12-23)
        message='no distance advantage'
        def errors(track): return [e for e in validator.validate(track,self.registry) if e.startswith('backstage_step') and message in e]
        self.assertEqual(errors(self.track),[])
        no_kicker=copy.deepcopy(self.track); no_kicker['ramps']=[r for r in no_kicker['ramps'] if r.get('route')!='backstage_step']
        self.assertTrue(errors(no_kicker),'without its kicker the route must be 5 % shorter')
        longer=copy.deepcopy(self.track); route=next(r for r in longer['shortcuts'] if r['id']=='backstage_step')
        mid=route['points'][len(route['points'])//2]; route['points'].insert(len(route['points'])//2,dict(mid,x=mid['x']+6.0))
        self.assertTrue(errors(longer),'a kicker route longer than the road is still rejected')
        renamed=copy.deepcopy(self.track)
        for item in renamed['shortcuts']+renamed['ramps']:
            for key in ('id','route'):
                if item.get(key)=='backstage_step': item[key]='another_step'
        self.assertTrue(any(e.startswith('another_step') and message in e for e in validator.validate(renamed,self.registry)),'a ramp of its own is no licence for another route')

    def test_route_endpoints_sit_on_the_road_or_in_the_lane_the_route_declares(self):
        """Frostfire Run's routes start in a lane of the widened road (`start_lane`): the validator accepts that, and nothing else off the road's centre line."""
        track=copy.deepcopy(self.track); route=track['shortcuts'][0]
        node=track['points'][route['node']-1]
        yaw=math.atan2(track['points'][route['node']]['x']-node['x'],track['points'][route['node']]['z']-node['z'])
        lane=5.0
        route['points'][0]['x']=node['x']+math.cos(yaw)*lane; route['points'][0]['z']=node['z']-math.sin(yaw)*lane
        last=track['points'][route['exit_node']-1]
        yaw_out=math.atan2(track['points'][route['exit_node']]['x']-last['x'],track['points'][route['exit_node']]['z']-last['z']) if route['exit_node']<len(track['points']) else yaw
        route['points'][-1]['x']=last['x']+math.cos(yaw_out)*lane; route['points'][-1]['z']=last['z']-math.sin(yaw_out)*lane
        node['width']=last['width']=route['width']+2*lane+2
        def endpoint_errors(t): return [e for e in validator.validate(t,self.registry) if 'route endpoint' in e]
        self.assertTrue(endpoint_errors(track),'an endpoint beside the centre line without a declared lane is rejected')
        route['start_lane']=lane
        self.assertEqual(endpoint_errors(track),[])
        route['start_lane']=lane+2                      # the declared lane is not where the route starts
        self.assertTrue(endpoint_errors(track))
        route['start_lane']=lane; node['width']=last['width']=route['width']+lane      # the deck would hang over the edge of the road
        self.assertTrue(endpoint_errors(track))

    def test_a_route_may_end_in_another_lane_than_it_started_in_if_it_declares_it(self):
        """Cathedral Circuit's cuts leave from the centre line and merge on the outer lane (`end_lane`, Sprint 6 C03-T15); the start keeps its own rule."""
        track=copy.deepcopy(self.track); route=track['shortcuts'][0]; route.pop('start_lane',None)
        last,after=track['points'][route['exit_node']-1],track['points'][route['exit_node']%len(track['points'])]
        yaw=math.atan2(after['x']-last['x'],after['z']-last['z']); lane=-4.0
        route['points'][-1]['x']=last['x']+math.cos(yaw)*lane; route['points'][-1]['z']=last['z']-math.sin(yaw)*lane
        last['width']=route['width']-2*lane+1
        def endpoint_errors(): return [e for e in validator.validate(track,self.registry) if 'route endpoint' in e]
        self.assertTrue(endpoint_errors(),'not declared')
        route['end_lane']=lane
        self.assertEqual(endpoint_errors(),[])
        route['end_lane']=lane-2
        self.assertTrue(endpoint_errors(),'the declared lane is not where the route ends')
        route['end_lane']=lane; last['width']=route['width']-lane
        self.assertTrue(endpoint_errors(),'the deck would hang over the edge of the road')

    def test_reject_unfair_or_broken_expanded_content(self):
        def errors(mutate):
            track=copy.deepcopy(self.track); mutate(track)
            return validator.validate(track,self.registry)
        def piston(t): t['timed_hazards'][0]['reach']=14
        def telegraph(t): t['timed_hazards'][0]['telegraph']=.2
        def idle(t): t['timed_hazards'][0]['extended']=3.0
        def respawn(t): t['respawns']=[r for r in t['respawns'] if r['node']!=t['checkpoints'][3]['node']]
        def lane(t): t['pulse_lanes'][0]['duty']=.95
        def landing(t): t['landing_zones'][0]['ramp']='missing_ramp'
        def ramp(t): t['ramps'][1]['offset']=30
        def chunk(t): t['chunks'][0]['nodes']=[1,5]
        def corridor(t): t['shortcuts'][0]['points'][2]['y']=1.0       # the Foundry Lane (shortcuts[1] is the Backstage Bridge since I01-T06)
        def length(t): t['points']=t['points'][:40]
        for mutate,message in [(piston,'free'),(telegraph,'telegraph'),(idle,'idle'),(respawn,'respawn'),(lane,'pulse lane'),
                               (landing,'landing zone'),(ramp,'leaves the road'),(chunk,'chunks'),(corridor,'ground level')]:
            with self.subTest(case=mutate.__name__):
                self.assertTrue(any(message in e for e in errors(mutate)),mutate.__name__)

    def test_a_held_hammer_keeps_its_warning_and_pause(self):
        # Sprint 6 I01-T09: a swing with a telegraph (the Resonance Hammers) must warn for a second while it is still high and keep a pause in every cycle
        hammers=[i for i,h in enumerate(self.track['timed_hazards']) if h.get('kind')=='swing' and h.get('telegraph')]
        self.assertEqual(len(hammers),2)
        def errors(change):
            track=copy.deepcopy(self.track); change(track['timed_hazards'][hammers[0]])
            return validator.validate(track,self.registry)
        self.assertEqual(errors(lambda h:None),[])
        def short(h): h['telegraph']=.5
        def no_pause(h): h['period']=h['telegraph']+h['strike']+h['extended']+h['retract']+.2
        def early(h): h['amplitude']=.4                                  # cocked so low that the head already hangs at kart height while the lamp lights
        def windup(h): h['windup']=.6
        for change,message in [(short,'telegraph of at least 1.0 s'),(no_pause,'idle time'),(early,'stay above the karts'),(windup,'wind-up')]:
            with self.subTest(case=change.__name__):
                self.assertTrue(any(message in e for e in errors(change)),(change.__name__,errors(change)))

    def test_a_scaffold_sweep_parks_on_the_shoulder_and_warns(self):
        # Sprint 6 I01-T11: a sweep (the Scaffold Sweeps) warns like a press, parks and creeps off the asphalt with room at the wall, takes only the side lane, and its
        # reach/length describe the arc it really sweeps
        sweeps=[i for i,h in enumerate(self.track['timed_hazards']) if h.get('kind')=='sweep']
        self.assertEqual(len(sweeps),2)
        def errors(change):
            track=copy.deepcopy(self.track); change(track['timed_hazards'][sweeps[0]])
            return validator.validate(track,self.registry)
        self.assertEqual(errors(lambda h:None),[])
        def short(h): h['telegraph']=.8
        def no_pause(h): h['period']=h['telegraph']+h['strike']+h['extended']+h['retract']+.2
        def on_road(h): h['hub_in']=3.7;h['lateral']=h['side']*(abs(h['lateral'])-1.1)
        def squeeze(h): h['hub_in']=1.6;h['lateral']=h['side']*(abs(h['lateral'])+1.0)
        def creep(h): h['creep']=.3
        def wide(h): h['creep']=0;h['arm']=14.0;h['reach']=round(h['hub_in']+14.0*math.sin(h['open'])+h['radius'],2);h['length']=30.0
        def lied(h): h['reach']=h['reach']-2
        def short_footprint(h): h['length']=4.0
        def ghost(h): h['penalty']=None
        for change,message in [(short,'telegraph of at least 1.0 s'),(no_pause,'idle time'),(on_road,'stay on the shoulder'),(squeeze,'fit between'),(creep,'creep outside'),
                               (wide,'leaves only'),(lied,'does not match the swept arc'),(short_footprint,'does not cover'),(ghost,'needs a hit penalty')]:
            with self.subTest(case=change.__name__):
                self.assertTrue(any(message in e for e in errors(change)),(change.__name__,errors(change)))

    def test_a_hot_grate_stays_a_drivable_surface(self):
        # Sprint 6 I01-T10: a grate (the Hot Grates) is a surface: no penalty or push, multipliers that leave a kart drivable, the burst's timing rules
        grates=[i for i,h in enumerate(self.track['timed_hazards']) if h.get('kind')=='grate' and h.get('cue') is None]
        self.assertEqual(len(grates),2)
        def errors(change):
            track=copy.deepcopy(self.track); change(track['timed_hazards'][grates[0]])
            return validator.validate(track,self.registry)
        self.assertEqual(errors(lambda h:None),[])
        def hit(h): h['penalty']=.8
        def ice(h): h['grip']=.3
        def stall(h): h['traction']=.2
        def short(h): h['telegraph']=.8
        def long_live(h): h['extended']=2.6; h['period']=8.0
        def no_turn(h): h['lat']=2.0
        def brake(h): h['speed']=.5
        def drain(h): h['charge']=.5
        for change,message in [(hit,'no penalty'),(no_turn,'lateral limit'),(ice,'grate grip'),(stall,'grate traction'),(short,'telegraph of at least 1.0 s'),(long_live,'design range'),
                               (brake,'top speed scrub'),(drain,'drift charge')]:
            with self.subTest(case=change.__name__):
                self.assertTrue(any(message in e for e in errors(change)),(change.__name__,errors(change)))

    def test_a_forge_grate_only_locks_the_steering(self):
        # Sprint 6 I01-T12: a forge grate (`cue` forge, the Forge Grates) shakes: a steering lock and a drag inside the grate rules, never a slide, a hit or a stop
        forge=[i for i,h in enumerate(self.track['timed_hazards']) if h.get('kind')=='grate' and h.get('cue')=='forge']
        self.assertEqual(len(forge),1)
        def errors(change):
            track=copy.deepcopy(self.track); change(track['timed_hazards'][forge[0]])
            return validator.validate(track,self.registry)
        self.assertEqual(errors(lambda h:None),[])
        def slide(h): h['grip']=.7
        def stall(h): h['traction']=.8
        def reward(h): h['charge']=1.5
        def corner(h): h['lat']=8.0
        def frozen(h): h['steer']=.1
        def loose(h): h['steer']=.9
        def unknown(h): h['cue']='lava'
        def hit(h): h['penalty']=.8
        def brake(h): h['speed']=.5
        def short(h): h['telegraph']=.8
        for change,message in [(slide,'only locks the steering'),(stall,'only locks the steering'),(reward,'only locks the steering'),(corner,'only locks the steering'),
                               (frozen,'forge grate steer'),(loose,'forge grate steer'),(unknown,'unknown grate cue'),(hit,'no penalty'),(brake,'top speed scrub'),
                               (short,'telegraph of at least 1.0 s')]:
            with self.subTest(case=change.__name__):
                self.assertTrue(any(message in e for e in errors(change)),(change.__name__,errors(change)))

    def test_expanded_geometry_stays_within_collision_budget(self):
        road,walls,ramps=geometry(self.track)
        total=1+len(road)+len(walls)+len(ramps)+len(route_geometry(self.track))+len(landmark_geometry(self.track))
        self.assertLess(total+len(route_walls(self.track)),1400)

    def test_reject_bad_landmark(self):
        for key,value,message in [('position',{'x':0,'y':0,'z':float('nan')},'landmark position'),
                                  ('yaw',None,'landmark yaw'),('asset','assets/source/missing.glb','landmark asset')]:
            with self.subTest(key=key):
                track=copy.deepcopy(self.track); track['landmarks'][0][key]=value
                self.assertTrue(any(message in e for e in validator.validate(track,self.registry)))
        # Iron Chorus V2 places no decorative physics, so attach a box to a landmark first.
        self.track['landmarks'][0]['collision_boxes']=[{'id':'foot','position':{'x':0,'y':1,'z':0},'size':[4.9,0,3]}]
        self.assertTrue(any('collision box size' in e for e in validator.validate(self.track,self.registry)))

    def test_landmark_collision_rotation(self):
        # A quarter turn must rotate a local right-hand box toward world -Z.
        track={'landmarks':[{'id':'wall','asset':'test.glb','position':{'x':10,'y':2,'z':20},
            'yaw':math.pi/2,'collision_boxes':[{'id':'foot','position':{'x':3,'y':4,'z':1},'size':[5,6,7]}]}]}
        id,x,y,z,w,h,d,yaw,pitch=landmark_geometry(track)[0]
        self.assertEqual(id,'wall_foot')
        for actual,expected in zip((x,y,z,w,h,d),(11,6,17,5,6,7)):
            self.assertAlmostEqual(actual,expected)
        # The generated collection carries one static body per landmark box, named landmark_<landmark>_<box>.
        self.track['landmarks'][0]['collision_boxes']=[{'id':'stack','position':{'x':0,'y':1,'z':0},'size':[4,2,3]}]
        scene=validator.artifacts(self.track)[1]
        self.assertIn('landmark_'+self.track['landmarks'][0]['id']+'_stack',scene)

    def test_backstage_bridge_is_an_open_deck_over_a_closed_pit(self):
        # Sprint 6 I01-T06 (BACKSTAGE BRIDGE = route backstage_cut): walled mouth and merge at road level, solid walled ramps, one open raised span in the
        # middle. Under the open legs the walls stand on the ground beyond the deck edge, and a cross piece at each end of the span joins them to the ramp walls:
        # a kart that falls off lands in a closed pit (the route fails, the kart is recovered) and never reaches the infield.
        from track_geometry import main_distance
        route=next(r for r in self.track['shortcuts'] if r['id']=='backstage_cut')
        self.assertEqual((route['name'],route['label'],route['kind']),('BACKSTAGE BRIDGE','BACKSTAGE BRIDGE','bridge'))
        self.assertGreaterEqual(route['ai_line_mistakes'],1)
        pts=route['points']; pit=route['deck_pit']; half=route['width']/2
        legs=list(zip(pts,pts[1:]))
        opened=[bool(a.get('open')) for a,_ in legs]
        first=opened.index(True); last=len(opened)-1-opened[::-1].index(True)
        self.assertTrue(all(opened[first:last+1]),'one open span')
        span=sum(math.hypot(b['x']-a['x'],b['z']-a['z']) for a,b in legs[first:last+1])
        self.assertGreaterEqual(span,25.0,'the open span is long enough to matter')
        self.assertGreaterEqual(min(p['y'] for p in pts[first:last+2]),1.0,'the open deck is at least 1 m above the yard')
        self.assertTrue(2.0<=max(p['y'] for p in pts)<=2.6,'the crest is about 2.3 m high')
        for a,b in legs:
            self.assertLessEqual(abs(b['y']-a['y'])/math.hypot(b['x']-a['x'],b['z']-a['z']),.15,'no grade above 15 %')
        self.assertEqual((pts[0]['y'],pts[-1]['y']),(0,0))
        for i,p in enumerate(pts):
            # a raised point never reaches over the asphalt (a low solid ramp may stand on the shoulder, behind its wall); the open deck keeps off the shoulder too:
            # no kart of the main line passes beneath it
            if p['y']>.05:
                self.assertGreater(main_distance(self.track,p['x'],p['z']),half)
            if first<=i<=last+1:
                self.assertGreater(main_distance(self.track,p['x'],p['z']),half+self.track['shoulder'])
        # The ramps are solid: the block under a raised leg that is not open reaches below the ground.
        only=dict(self.track,shortcuts=[route])
        own=route_geometry(only)
        for (a,b),piece,is_open in zip(legs,own,opened):
            if not is_open and max(a['y'],b['y'])>.05:
                self.assertLess(piece[1]-piece[4]/2,0.0,'a solid ramp leg reaches the ground')
            elif is_open:
                self.assertAlmostEqual(piece[4],.24,msg='an open leg is a thin deck')
        # The pit: ground walls deck_pit.offset beyond the deck edge along the open legs, both sides, and the cross pieces at both ends of the span.
        walls=route_walls(only)
        ground=[w for w in walls if abs(w[1]-pit['height']/2)<1e-6 and abs(w[4]-pit['height'])<1e-6]
        cross=[w for w in ground if abs(w[5]-pit['offset']-.25)<1e-6]
        self.assertEqual(len(cross),4,'two cross pieces (one per side) at each end of the open span')
        along=[w for w in ground if w not in cross]
        self.assertGreaterEqual(len(along),2*(last-first+1),'pit walls on both sides of every open leg')
        # The confirm gate stands beyond the main road: a kart that only passes the mouth never starts the route.
        gate=pts[route['confirm_gate']-1]
        self.assertGreater(main_distance(self.track,gate['x'],gate['z']),half)
        # The hall stands on the ground; the deck runs through it above its floor.
        hall=next(l for l in self.track['landmarks'] if l['id']=='backstage_hall_1')
        self.assertAlmostEqual(hall['position'].get('y',0),0.0)

    def test_foundry_lane_is_a_walled_s_with_its_towers_outside(self):
        # Sprint 6 I01-T05 follow-up (FOUNDRY LANE = route amp_cut): the corridor is an S between its walls, nothing solid stands in the lane.
        # The mouth leg keeps its length (the flared entry gate stays put), the S turns both ways by 15+ degrees, and the last legs run on the chord.
        # The rack towers stand behind the outside walls, no collision box, front to the lane; the name board spans the corridor on the wall line.
        route=next(r for r in self.track['shortcuts'] if r['id']=='amp_cut')
        self.assertEqual((route['name'],route['label']),('FOUNDRY LANE','FOUNDRY LANE'))
        pts=route['points']
        a,b=pts[0],pts[-1]; dx,dz=b['x']-a['x'],b['z']-a['z']; chord=math.hypot(dx,dz)
        self.assertAlmostEqual(math.hypot(pts[1]['x']-a['x'],pts[1]['z']-a['z']),chord/4,delta=.2)
        heads=[math.atan2(q['x']-p['x'],q['z']-p['z']) for p,q in zip(pts,pts[1:])]
        rel=[math.degrees(math.atan2(math.sin(h-heads[0]),math.cos(h-heads[0]))) for h in heads]
        self.assertGreater(max(rel),15); self.assertLess(min(rel),-15)
        self.assertLess(abs(rel[-1]),.5); self.assertLess(abs(rel[-2]),2.0)
        def corridor_distance(x,z):
            best=1e9
            for p,q in zip(pts,pts[1:]):
                ex,ez=q['x']-p['x'],q['z']-p['z']; u=max(0,min(1,((x-p['x'])*ex+(z-p['z'])*ez)/(ex*ex+ez*ez)))
                best=min(best,math.hypot(x-p['x']-ex*u,z-p['z']-ez*u))
            return best
        racks=[l for l in self.track['landmarks'] if l['id'].startswith('foundry_rack')]
        self.assertGreaterEqual(len(racks),2)
        for rack in racks:
            x,z=rack['position']['x'],rack['position']['z']
            self.assertNotIn('collision_boxes',rack)
            self.assertGreaterEqual(corridor_distance(x,z)-1.4,route['width']/2+.35+.25+1.0,rack['id']+': behind the corridor wall')
            facing=(math.sin(rack['yaw']),math.cos(rack['yaw']))
            nearest=min(pts,key=lambda q:math.hypot(q['x']-x,q['z']-z))
            self.assertGreater(facing[0]*(nearest['x']-x)+facing[1]*(nearest['z']-z),0,rack['id']+': its front faces the lane')
        gates=[l for l in self.track['landmarks'] if l['id'].startswith('foundry_gate')]
        self.assertEqual(len(gates),1)
        gate=gates[0]; self.assertNotIn('collision_boxes',gate)
        self.assertAlmostEqual(math.hypot(gate['position']['x']-pts[1]['x'],gate['position']['z']-pts[1]['z']),0,delta=.01)
        self.assertGreater(gate['scale'][0]*3.36,route['width']/2+.3,'the board posts stand on the corridor walls, not in the lane')
        self.assertFalse(any(l['id'].startswith('foundry') and l.get('collision_boxes') for l in self.track['landmarks']))

    def test_landmark_source_fingerprint(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); asset=root/'prop.glb'; asset.write_bytes(b'first export')
            track={'landmarks':[{'asset':'prop.glb'}]}
            before=validator.landmark_source_hashes(track,root)
            asset.write_bytes(b'polished export')
            self.assertNotEqual(before,validator.landmark_source_hashes(track,root))

    def test_production_art_content(self):
        self.track['art_zones'][0]['nodes']=[1,96]
        # Iron Chorus V2 has no skyline ring; give the validator one compound to reject.
        self.track['skyline_compounds']=[{'x':-85.0,'z':0.0,'width':18,'height':-1,'depth':12,'yaw':1.571}]
        self.track['visual_kit']['stage-truss']='assets/source/truss.glb'
        errors=validator.validate(self.track,self.registry)
        for message in ('cover the lap','skyline compound','visual kit asset'):
            self.assertTrue(any(message in e for e in errors))

    def test_landmark_collision_clears_driving_surfaces(self):
        def axes(yaw): return [(math.cos(yaw),-math.sin(yaw)),(math.sin(yaw),math.cos(yaw))]
        def overlaps(a,b):
            ax,az,aw,ad,ay=a; bx,bz,bw,bd,by=b
            for ux,uz in axes(ay)+axes(by):
                gap=abs((ax-bx)*ux+(az-bz)*uz)
                ar=sum(abs(vx*ux+vz*uz)*r for (vx,vz),r in zip(axes(ay),(aw/2,ad/2)))
                br=sum(abs(vx*ux+vz*uz)*r for (vx,vz),r in zip(axes(by),(bw/2,bd/2)))
                if gap>=ar+br: return False
            return True
        main=geometry(self.track)[0]; surfaces=main+route_geometry(self.track)
        for name,x,y,z,w,h,d,yaw,pitch in landmark_geometry(self.track):
            for rx,ry,rz,rw,rh,rd,ra,rp in surfaces:
                self.assertFalse(overlaps((x,z,w,d,yaw),(rx,rz,rw,rd,ra)),name)

    def test_music_palette_controls_use_section_and_remix(self):
        self.assertEqual(validator.run('''
local output
go={set=function(url,key,value) output=value end}
vmath={vector4=function(x,y,z,w) return {x=x,y=y,z=z,w=w} end}
local world=require 'game.worlds.metal.world'
local s={world=world,section='verse',clock={time=0},karts={{remix_time=0}}}
local p=require 'game.core.audio.presentation'
p.step(s); local verse=output
s.section='solo'; p.step(s)
assert(output.w>verse.w and output.x>verse.x,'Solo section must emphasize route lighting')
s.karts[1].remix_time=1; p.step(s)
assert(output.x==world.environment.remix_energy and output.w==output.x,'Amplify must override both groups')
'''),0)
