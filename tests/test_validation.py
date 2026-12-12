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
        def corridor(t): t['shortcuts'][1]['points'][2]['y']=1.0
        def length(t): t['points']=t['points'][:40]
        for mutate,message in [(piston,'free'),(telegraph,'telegraph'),(idle,'idle'),(respawn,'respawn'),(lane,'pulse lane'),
                               (landing,'landing zone'),(ramp,'leaves the road'),(chunk,'chunks'),(corridor,'ground level')]:
            with self.subTest(case=mutate.__name__):
                self.assertTrue(any(message in e for e in errors(mutate)),mutate.__name__)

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

    def test_backstage_cut_crates_are_real_obstacles_with_a_free_lane(self):
        # The crates inside the Backstage Cut carry collision boxes, hug the corridor walls, leave a lane a kart can weave through
        # and stay clear of the route line the AI follows.
        route=next(r for r in self.track['shortcuts'] if r['id']=='backstage_cut')
        crates=[l for l in self.track['landmarks'] if l['id'].startswith('cut_crate')]
        self.assertGreaterEqual(len(crates),4)
        pts=route['points']; a,b=pts[0],pts[-1]; dx,dz=b['x']-a['x'],b['z']-a['z']; length=math.hypot(dx,dz)
        def lateral(x,z): return ((x-a['x'])*dz-(z-a['z'])*dx)/length          # signed distance from the corridor centre line
        for crate in crates:
            self.assertTrue(crate['collision_boxes'],crate['id'])
            box=crate['collision_boxes'][0]; half=box['size'][2]/2
            lat=abs(lateral(crate['position']['x'],crate['position']['z']))
            self.assertLessEqual(lat+half,route['width']/2+.15,crate['id']+': inside the corridor')
            self.assertGreaterEqual(route['width']/2+(lat-half),3.2,crate['id']+': a kart-wide lane stays free')
            # The AI line passes the crate with at least a kart half width (1 m) plus margin between line and crate edge.
            nearest=min(pts,key=lambda q:math.hypot(q['x']-crate['position']['x'],q['z']-crate['position']['z']))
            gap=abs(lateral(nearest['x'],nearest['z'])-lateral(crate['position']['x'],crate['position']['z']))-half
            self.assertGreaterEqual(gap,1.2,crate['id']+': the route line clears the crate')

    def test_amp_cut_racks_pinch_entry_and_exit(self):
        # Sprint 6 I01-T05 (Foundry Lane = the Amp Cut): one rack tower on the right wall behind the mouth, one on the left wall before the merge.
        # Each carries a collision box inside the corridor, leaves a lane a kart fits through and stays clear of the route line (the corridor centre).
        route=next(r for r in self.track['shortcuts'] if r['id']=='amp_cut')
        racks=sorted((l for l in self.track['landmarks'] if l['id'].startswith('foundry_rack')),key=lambda l:l['id'])
        self.assertEqual(len(racks),2)
        pts=route['points']; a,b=pts[0],pts[-1]; dx,dz=b['x']-a['x'],b['z']-a['z']; length=math.hypot(dx,dz)
        def lateral(x,z): return ((x-a['x'])*dz-(z-a['z'])*dx)/length
        def along(x,z): return ((x-a['x'])*dx+(z-a['z'])*dz)/length/length
        sides=[]
        for rack in racks:
            box=rack['collision_boxes'][0]; half=box['size'][2]/2
            x,z=rack['position']['x'],rack['position']['z']; lat=lateral(x,z); sides.append((along(x,z),lat>0))
            self.assertLessEqual(abs(lat)+half,route['width']/2+.15,rack['id']+': inside the corridor')
            self.assertGreaterEqual(route['width']/2+(abs(lat)-half),3.2,rack['id']+': a kart-wide lane stays free')
            nearest=min(pts,key=lambda q:math.hypot(q['x']-x,q['z']-z))
            self.assertGreaterEqual(abs(lateral(nearest['x'],nearest['z'])-lat)-half,1.19,rack['id']+': the route line clears the rack (1.2 m, positions in mm)')
        sides.sort()
        self.assertTrue(.25<sides[0][0]<.5 and .5<sides[1][0]<.8,sides)
        self.assertNotEqual(sides[0][1],sides[1][1],'entry and exit pinch from opposite walls')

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
            # The Backstage Cut crates and the Foundry Lane rack towers stand in their corridors on purpose (see the obstacle tests): they only keep off the main road.
            for rx,ry,rz,rw,rh,rd,ra,rp in (main if name.startswith(('cut_crate','foundry_rack')) else surfaces):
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
