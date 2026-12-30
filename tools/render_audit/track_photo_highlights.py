"""Highlight shot definitions of the World 01 track screenshots: cameras placed relative to real nodes, shortcuts and the pit lane of each track.

Every entry is a dict consumed by track_photo_shots.py. `final` shots are the ones delivered; the rest are scouting candidates.
Camera helpers work in the racing-line frame of a node: back (metres behind the heading), side (metres to the left of travel), up (metres above the road).
"""
import math


class Lines:
    def __init__(self, data):
        self.data = data
        self.points = data['points']
        self.routes = {r['id']: r for r in data.get('shortcuts', [])}
        self.pit = data.get('pitlane')

    def nearest(self, x, z):
        """1-based index of the racing-line node closest to a world position."""
        return min(range(len(self.points)), key=lambda i: (self.points[i]['x'] - x) ** 2 + (self.points[i]['z'] - z) ** 2) + 1

    def node(self, n, lane=0.0):
        """(x, y, z, yaw) of a racing-line node (1-based) with a lane offset to the left."""
        pts = self.points
        a = pts[(n - 1) % len(pts)]
        b = pts[n % len(pts)]
        yaw = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
        return (a['x'] + math.cos(yaw) * lane, a.get('y', 0.0), a['z'] - math.sin(yaw) * lane, yaw)

    def route(self, rid, index, lane=0.0):
        pts = self.routes[rid]['points']
        i = max(0, min(index, len(pts) - 2))
        a, b = pts[i], pts[i + 1]
        yaw = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
        return (a['x'] + math.cos(yaw) * lane, a.get('y', 0.0), a['z'] - math.sin(yaw) * lane, yaw)

    def pit_point(self, index, lane=0.0):
        pts = self.pit['points']
        i = max(0, min(index, len(pts) - 2))
        a, b = pts[i], pts[i + 1]
        yaw = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
        return (a['x'] + math.cos(yaw) * lane, self.points[self.pit['entry_node'] - 1].get('y', 0.0), a['z'] - math.sin(yaw) * lane, yaw)


def frame(pose, back=0.0, side=0.0, up=0.0):
    """World point at (back, side, up) in the frame of a pose (x, y, z, yaw): forward is +, so a point ahead of the pose has back < 0."""
    x, y, z, yaw = pose
    s, c = math.sin(yaw), math.cos(yaw)
    return (x - s * back + c * side, y + up, z - c * back - s * side)


def look_at(pose, ahead=0.0, side=0.0, up=0.0):
    return frame(pose, -ahead, side, up)


def spec(pos, look, fov=50.0, near=0.25, far=1800.0, up=None, rel=None, freeze=None, trace=None, field=None, haze=None, preroll=None):
    parts = ['pos=%.2f,%.2f,%.2f' % tuple(pos), 'look=%.2f,%.2f,%.2f' % tuple(look), 'fov=%.1f' % fov, 'near=%.2f' % near, 'far=%.0f' % far]
    if up:
        parts.append('up=%.3f,%.3f,%.3f' % tuple(up))
    if rel:
        parts.append('rel=%d' % rel)
    if haze:
        parts.append('haze=%d,%d,%.2f' % haze)
    if field:
        parts.append('field_n=' + ','.join('%d' % v[0] for v in field))
        parts.append('field_l=' + ','.join('%.1f' % v[1] for v in field))
    if trace:
        parts.append('trace=%.2f' % trace)
    if preroll:
        parts.append('preroll=%.1f' % preroll)
    parts.append('freeze=%s' % ('%.2f' % freeze if freeze is not None else '-1'))
    return ';'.join(parts)


HIGHLIGHT_QUALITY = 'shadow_distance=200,shadow_size=4096,prop_distance=3'


def shot(id, title, section, perspective, photo, desc='', weather='clear', review=None, final=False, **extra):
    d = dict(id=id, category='highlight', title=title, section=section, perspective=perspective, photo=photo, desc=desc,
             weather=weather, quality=HIGHLIGHT_QUALITY, final=final)
    if review:
        d.update(review)
    d.update(extra)
    return d


# The delivered highlights per track (everything else in the functions below is a scouting candidate).
FINAL = {
    'razorline_riot': ['grid_hero', 'start_finish_wide', 'pit_lane_high', 'kicker_front_low', 'kicker_side', 'knife_alley_b', 'bridge_below',
                       'core_press', 'core_hall', 'catwalk_jump_low', 'catwalk_entry', 'driftwall', 'citadel'],
    'cathedral_of_ash': ['grid_hero', 'start_finish_wide', 'pit_lane_high', 'nave_chase', 'transept_curves', 'cloister_cut', 'gap_front_low', 'gap_side_r',
                         'bell_high', 'bell_wide_a', 'bell_pendulum', 'final_nave', 'statue_landmark', 'bell_tower_landmark_b'],
    'machine_reign': ['grid_hero', 'start_finish_wide', 'pit_lane', 'climb_chase', 'bridge_wide', 'bridge_kicker_side',
                      'rockfall', 'forge_hall', 'furnace_cut', 'hammer_press', 'hammer_front_low', 'hammer_side', 'tunnel_cut', 'tunnel_hairpin', 'forge_portal'],
    'frostfire_run': ['grid_hero', 'start_finish_wide', 'pit_lane', 'fang_chase', 'split_signs', 'high_road', 'dragon_maw_front', 'dragon_maw_chase',
                      'leap_front_low', 'leap_side', 'glacier_cut', 'valhalla_descent', 'valhalla_front_low', 'valhalla_side', 'icefall_grand',
                      'bonus_fang_snow', 'bonus_maw_snow'],
    'iron_chorus': ['grid_hero', 'start_finish_wide', 'stage_titan', 'pit_lane_high', 'jump_front_low', 'jump_side',
                    'canyon_hairpin', 'amp_cut', 'backstage_cut', 'guitar_neck_b', 'forge_press',
                    'bonus_jump_rain', 'bonus_hairpin_storm'],
}


def highlights(track_id, data):
    lines = Lines(data)
    fn = globals().get('highlights_' + track_id)
    shots = fn(lines) if fn else []
    for d in shots:
        d['final'] = d['id'] in FINAL.get(track_id, [])
    return shots


# ----------------------------------------------------------------------------------------------------------------------------------------------------
def pit_metres(L, index):
    pts = L.pit['points']
    return sum(math.hypot(pts[i]['x'] - pts[i - 1]['x'], pts[i]['z'] - pts[i - 1]['z']) for i in range(1, index + 1))


def highlights_iron_chorus(L):
    s = []
    g = L.node(1)
    s.append(shot('grid_hero', 'Start grid', 'Start grid and finish gantry', 'Raised rear three-quarter over the grid',
                  spec(frame(g, back=30, side=-13, up=6), look_at(g, ahead=22, side=2, up=4), fov=46)))
    s.append(shot('start_finish_wide', 'Start / finish wide', 'Start grid and arena straight', 'Raised wide shot from the pit side',
                  spec(frame(g, back=26, side=30, up=11), look_at(g, ahead=40, side=-2, up=3), fov=58)))
    # Main Stage Titan at (0, 0, 252): the field on the arena straight with the burst jets
    n = L.node(30)
    s.append(shot('stage_titan', 'Main Stage Titan', 'Arena straight with the Main Stage Titan', 'Low wide shot up the straight',
                  spec((6, 2.4, 150), (0, 22, 252), fov=62, freeze=1.4, field=[(-5, -4), (-9, 3), (4, 4), (8, -3), (12, 0)]),
                  review=dict(review_node=26, review_speed=26)))
    n = L.node(36)
    s.append(shot('stage_jets', 'Stage fire jets', 'Burst jets beside the Main Stage', 'Low side view with the jet erupting',
                  spec((8, 1.6, -8), (-2, 2.5, 10), fov=55, rel=1, freeze=1.0),
                  review=dict(review_node=30, review_speed=24, review_clock='1.5')))
    # pit lane: lane runs at x = -27 beside the start straight, the bays stand at x = -36 .. -40
    p34 = L.pit_point(34)
    s.append(shot('pit_lane', 'Pit lane', 'Pit lane beside the start straight', 'Raised view across the pit wall into the lane',
                  spec(frame(p34, back=16, side=15, up=6), look_at(p34, ahead=16, side=-4, up=1.2), fov=54, freeze=0.6),
                  review=dict(review_pit=int(pit_metres(L, 34)) + 8, review_speed=12)))
    s.append(shot('pit_lane_high', 'Pit lane overview', 'Pit lane and bays', 'High three-quarter over the pit lane',
                  spec(frame(p34, back=40, side=34, up=26), look_at(p34, ahead=6, side=-10, up=0), fov=50, freeze=0.6),
                  review=dict(review_pit=int(pit_metres(L, 34)) + 8, review_speed=12)))
    # speaker jump (risk ramp at node 329): airborne t = 2.1 .. 3.1 s from node 322 with lane 6.5
    jr = dict(review_node=322, review_speed=26)
    s.append(shot('jump_front_low', 'Risk jump, front low', 'Speaker jump risk ramp', 'Low front view of the kart flying overhead',
                  spec((3.5, -2.6, 11), (0, 0.6, 0), fov=46, rel=1, freeze=2.5), review=dict(jr, review_lane=6.5)))
    s.append(shot('jump_side', 'Risk jump, side', 'Speaker jump risk ramp', 'Side view at the apex',
                  spec((10.5, -1.0, 3.5), (0, 0.4, 1.5), fov=44, rel=1, freeze=2.5), review=dict(jr, review_lane=6.5)))
    s.append(shot('jump_high', 'Risk jump, from above', 'Speaker jump ramps and landing', 'Raised three-quarter from behind',
                  spec((5, 3.8, -11), (0, -0.5, 6), fov=48, rel=1, freeze=2.5), review=dict(jr, review_lane=6.5)))
    # guitar bridge: the road climbs over the giant guitar (-97, 0, 386)
    ng = L.nearest(-97, 386)
    s.append(shot('guitar_bridge_low', 'Giant guitar bridge, from below', 'Guitar bridge climb', 'Low outside view up at the bridge deck',
                  spec((24, -8.5, 12), (-3, 1.2, -1), fov=64, rel=1, freeze=0.3), review=dict(review_node=ng - 6, review_speed=24)))
    s.append(shot('guitar_bridge_wide', 'Giant guitar bridge, wide', 'Guitar bridge and the giant guitar', 'Wide landscape shot of the neck',
                  spec((-44, 2.0, 318), (-97, 9, 386), fov=62, freeze=0.5), review=dict(review_node=ng - 14, review_speed=24)))
    # forge presses (node 228, 251 ..): the clock is held where the press is down
    s.append(shot('forge_press', 'Forge presses', 'Steelworks press gauntlet', 'Low rear view into the press lane',
                  spec((6.0, 2.6, -9.0), (0, 1.8, 12), fov=56, rel=1, freeze=0.5),
                  review=dict(review_node=222, review_speed=20, review_clock='1.3')))
    s.append(shot('forge_press_side', 'Forge presses, side', 'Steelworks press gauntlet', 'Side view of the press stroke',
                  spec((11, 2.0, 7), (0, 1.5, 6), fov=50, rel=1, freeze=0.5),
                  review=dict(review_node=222, review_speed=20, review_clock='1.3')))
    # amp canyon hairpin around node 96
    for tag, node, rel_cam, look in (('a', ng - 4, (3.5, 6.5, -13), (0, 0.0, 10)), ('b', ng + 14, (-6, 9, -16), (0, -1.0, 10)), ('c', 150, (4, 5.0, -12), (0, 0.5, 10))):
        s.append(shot('guitar_neck_' + tag, 'Guitar bridge deck ' + tag, 'Guitar bridge deck', 'Raised chase view on the bridge',
                      spec(rel_cam, look, fov=58, rel=1, freeze=0.5), review=dict(review_node=node, review_speed=22)))
    f228 = L.node(228)
    s.append(shot('press_front', 'Forge press, front', 'Forge press gauntlet', 'Low front view into the press',
                  spec(frame(f228, back=-15, side=3, up=1.8), look_at(f228, ahead=4, side=3, up=2.2), fov=56, freeze=2.3),
                  review=dict(review_node=222, review_speed=14, review_clock='1.3')))
    s.append(shot('press_high', 'Forge press, raised', 'Forge press gauntlet', 'Raised three-quarter on the press lane',
                  spec(frame(f228, back=14, side=11, up=9), look_at(f228, ahead=0, side=0, up=1.0), fov=52, freeze=0.6),
                  review=dict(review_node=220, review_speed=14, review_clock='1.3')))
    j38 = L.node(38)
    s.append(shot('jets_front', 'Stage fire jets, front', 'Burst jets beside the Main Stage', 'Low front view into the erupting jet',
                  spec(frame(j38, back=-22, side=2, up=1.6), look_at(j38, ahead=0, side=0, up=3.5), fov=56, freeze=0.6),
                  review=dict(review_node=30, review_speed=16, review_clock='1.8')))
    s.append(shot('stage_jets_crowd', 'Stage fire jets and crowd', 'Burst jets beside the Main Stage', 'Side view with the jet and the kart',
                  spec(frame(j38, back=8, side=13, up=3), look_at(j38, ahead=0, side=0, up=3.0), fov=54, freeze=0.6),
                  review=dict(review_node=32, review_speed=16, review_clock='1.8')))
    s.append(shot('canyon_hairpin', 'Amp canyon hairpin', 'Amp canyon hairpin', 'Raised outside view into the hairpin',
                  spec((-13, 7, -8), (4, 0.5, 14), fov=56, rel=1, freeze=1.4), review=dict(review_node=86, review_speed=24)))
    s.append(shot('amp_cut', 'Amp cut shortcut', 'Amp cut corridor', 'Behind and above the kart entering the corridor',
                  spec((2.5, 3.4, -9), (0, 0.8, 10), fov=58, rel=1, freeze=0.8), review=dict(review_route='amp_cut:6', review_speed=20)))
    s.append(shot('backstage_cut', 'Backstage cut shortcut', 'Backstage crate slalom', 'Low chase view in the crate slalom',
                  spec((2.2, 1.8, -7.5), (0, 0.9, 9), fov=60, rel=1, freeze=0.8), review=dict(review_route='backstage_cut:22', review_speed=18)))
    jr = dict(review_node=322, review_speed=26, review_lane=6.5)
    s.append(shot('bonus_jump_rain', 'Risk jump in heavy rain', 'Speaker jump risk ramp', 'Low front view of the kart flying overhead (heavy rain)',
                  spec((3.5, -2.6, 11), (0, 0.6, 0), fov=46, rel=1, freeze=2.5, preroll=14), review=jr, weather='heavy_rain'))
    s.append(shot('bonus_hairpin_storm', 'Amp canyon hairpin in the storm', 'Amp canyon hairpin', 'Raised outside view into the hairpin (heavy rain, storm)',
                  spec((-13, 7, -8), (4, 0.5, 14), fov=56, rel=1, freeze=1.4, preroll=14), review=dict(review_node=86, review_speed=24), weather='heavy_rain'))
    s.append(shot('finale', 'Main stage finale', 'Finale sweep onto the Main Stage straight', 'Low front view of the closing sweep',
                  spec((3.0, 1.0, 13), (0, 1.1, 0), fov=54, rel=1, freeze=1.0), review=dict(review_node=348, review_speed=26)))
    return s


# ----------------------------------------------------------------------------------------------------------------------------------------------------
def chase(id, title, section, perspective, cam, look, review, fov=58, freeze=0.6, weather='clear', preroll=None, field=None, **extra):
    """A shot with the camera in the frame of kart 1 (cam/look = left, up from the road, ahead)."""
    return shot(id, title, section, perspective, spec(cam, look, fov=fov, rel=1, freeze=freeze, preroll=preroll, field=field), review=review, weather=weather, **extra)


def grid_shots(L, back=30, side=-13, up=6, wide_side=30):
    g = L.node(1)
    return [shot('grid_hero', 'Start grid', 'Start grid and finish gantry', 'Raised rear three-quarter over the grid',
                 spec(frame(g, back=back, side=side, up=up), look_at(g, ahead=22, side=2, up=4), fov=46)),
            shot('start_finish_wide', 'Start / finish wide', 'Start grid and start straight', 'Raised wide shot from the pit side',
                 spec(frame(g, back=26, side=wide_side, up=11), look_at(g, ahead=40, side=-2 if wide_side>0 else 2, up=3), fov=58))]


def pit_shot(L, index, back=40, side=34, up=26, ahead=6, lat=-10, speed=12, **extra):
    p = L.pit_point(index)
    return shot('pit_lane_high', 'Pit lane', 'Pit lane beside the start straight', 'High three-quarter over the pit lane and its bays',
                spec(frame(p, back=back, side=side, up=up), look_at(p, ahead=ahead, side=lat, up=0), fov=50, freeze=0.6),
                review=dict(review_pit=int(pit_metres(L, index)) + 8, review_speed=speed), **extra)


def highlights_razorline_riot(L):
    s = grid_shots(L, wide_side=-24)
    s.append(pit_shot(L, 60))
    # risk kicker at node 21: start close so that the driver stays on the risk ramp
    kr = dict(review_node=20, review_speed=25, review_lane=4.9)
    s.append(chase('kicker_front_low', 'Risk kicker, front low', 'Kicker risk ramp', 'Low front view of the kart leaving the ramp', (3.5, -4.0, 11), (0, 0.6, 0), kr, fov=46, freeze=1.0))
    s.append(chase('kicker_side', 'Risk kicker, side', 'Kicker risk ramp', 'Side view in the air', (10.5, -3.0, 3.5), (0, 0.4, 1.5), kr, fov=44, freeze=1.0))
    s.append(chase('kicker_high', 'Risk kicker, from behind', 'Kicker risk ramp and landing', 'Raised chase view', (4, 2.0, -11), (0, -2.0, 8), kr, fov=50, freeze=1.0))
    # knife alley and its jets
    s.append(chase('knife_alley', 'Knife Alley', 'Knife Alley direction changes', 'Raised outside view into the alley', (4.5, 5, -10), (0, 0.5, 12), dict(review_node=38, review_speed=22), freeze=1.0))
    s.append(chase('knife_alley_b', 'Knife Alley, low', 'Knife Alley direction changes', 'Low chase view between the steel walls', (-3.5, 2.0, -9), (0, 1.0, 12), dict(review_node=38, review_speed=22), freeze=1.0))
    s.append(chase('knife_alley_c', 'Knife Alley, drift', 'Knife Alley direction changes', 'Raised chase view', (0, 6.5, -13), (0, 0.0, 10), dict(review_node=44, review_speed=22), freeze=1.0))
    j46 = L.node(46)
    s.append(shot('alley_jets', 'Knife Alley fire jets', 'Burst jets in Knife Alley', 'Low front view into the erupting jet',
                  spec(frame(j46, back=-15, side=2, up=1.7), look_at(j46, ahead=0, side=0, up=2.4), fov=56, freeze=0.8),
                  review=dict(review_node=38, review_speed=14, review_clock='1.7')))
    # razor bridge
    s.append(chase('bridge_below', 'Razor Bridge from below', 'Razor Bridge deck', 'Low outside view up at the raised bridge', (22, -7.5, 14), (-2, 0.5, -1), dict(review_node=96, review_speed=24), fov=62, freeze=0.3))
    s.append(chase('bridge_chase', 'Razor Bridge chase', 'Razor Bridge deck', 'Raised chase view on the narrow bridge', (-4.5, 5, -14), (0, 0.5, 10), dict(review_node=100, review_speed=24), fov=58, freeze=0.5))
    # core pit presses
    s.append(chase('core_press', 'Core Pit presses', 'Core Pit press gauntlet', 'Low chase view into the hanging presses', (5, 2.4, -10), (0, 2.0, 12), dict(review_node=181, review_speed=18, review_clock='1.5'), freeze=0.8))
    s.append(chase('core_hall', 'Core Pit hall', 'Core Pit industrial hall', 'Raised chase view in the dark hall', (-4, 4.5, -12), (0, 1.5, 10), dict(review_node=165, review_speed=20), freeze=0.6))
    # catwalk cut: the jump over the pit
    cr = dict(review_route='catwalk_cut:0', review_speed=20)
    s.append(chase('catwalk_jump_low', 'Catwalk Cut jump, low', 'Catwalk Cut kicker over the pit', 'Low view of the kart flying over the pit', (8, -3.8, 8), (0, 0.4, 0), cr, fov=50, freeze=2.6))
    s.append(chase('catwalk_jump_wide', 'Catwalk Cut jump, wide', 'Catwalk Cut kicker over the pit', 'Wide side view with the crane and the pit', (20, -2.5, 4), (0, -1.5, 3), cr, fov=60, freeze=2.6))
    s.append(chase('catwalk_entry', 'Catwalk Cut entry', 'Catwalk Cut shortcut gate', 'Raised chase view at the shortcut gate', (3, 4, -12), (0, 0.5, 10), dict(review_node=215, review_speed=20), freeze=0.8))
    # driftwall ring and finale
    s.append(chase('driftwall', 'Driftwall Ring', 'Driftwall Ring sweepers', 'Outside view on the high painted driftwall', (6.5, 4, -12), (0, 0.6, 10), dict(review_node=268, review_speed=26), freeze=1.0))
    s.append(chase('finale_chicane', 'Riot Finale chicane', 'Knife chicane before the arena', 'Raised chase view into the chicane', (4, 3.0, -10), (0, 0.5, 10), dict(review_node=350, review_speed=24), freeze=0.8))
    s.append(chase('bonus_catwalk_rain', 'Catwalk Cut jump in heavy rain', 'Catwalk Cut kicker over the pit', 'Low view of the kart flying over the pit (heavy rain)',
                   (8, -3.8, 8), (0, 0.4, 0), cr, fov=50, freeze=2.6, weather='heavy_rain', preroll=14))
    s.append(chase('bonus_kicker_rain', 'Risk kicker in heavy rain', 'Kicker risk ramp', 'Side view in the air (heavy rain)',
                   (10.5, -3.0, 3.5), (0, 0.4, 1.5), kr, fov=44, freeze=1.0, weather='heavy_rain', preroll=14))
    s.append(shot('citadel', 'Riot Citadel', 'Riot Citadel beside Knife Alley', 'Wide view of the citadel from the road',
                  spec((50, 6, 190), (78, 14, 252), fov=62, freeze=0.8), review=dict(review_node=30, review_speed=20)))
    return s


def highlights_cathedral_of_ash(L):
    s = grid_shots(L, wide_side=-24)
    s.append(pit_shot(L, 60))
    n = L.node(10)
    s.append(shot('nave_rose_window', 'Nave and rose window', 'Nave straight toward the Grand Rose Window', 'Low wide shot up the nave',
                  spec((-3, 2.6, 30), (6, 9, 266), fov=60, freeze=1.2), review=dict(review_node=6, review_speed=22)))
    s.append(chase('nave_chase', 'Nave colonnade', 'Nave colonnades', 'Low chase view between the colonnades', (3.0, 1.8, -8), (0, 2.0, 14), dict(review_node=8, review_speed=22), freeze=0.8, fov=60))
    # north transept falling ruins (press at node 39, 48): clock held where the block lies on the road
    s.append(chase('transept_fall', 'Falling ruins', 'North Transept falling masonry', 'Low chase view toward the fallen block', (4, 2.4, -10), (0, 1.8, 12), dict(review_node=31, review_speed=16, review_clock='2.6'), freeze=1.2))
    s.append(chase('transept_curves', 'North Transept', 'North Transept curves between the broken halls', 'Raised chase view', (-4, 5, -12), (0, 0.5, 10), dict(review_node=52, review_speed=22), freeze=0.8))
    s.append(chase('apse_sweep', 'Grand Apse sweep', 'Grand Apse climbing sweep', 'Raised outside chase view', (-7, 4.5, -11), (2, 0.5, 10), dict(review_node=78, review_speed=24), freeze=0.8))
    s.append(chase('south_transept', 'South Transept', 'South Transept technical turns and gargoyles', 'Low chase view toward the gargoyle jets', (4, 2.6, -10), (0, 1.8, 12), dict(review_node=104, review_speed=18, review_clock='1.5'), freeze=1.2))
    # cloister ring and the cut
    s.append(chase('cloister_ring', 'Cloister ring', 'Cloister around the courtyard', 'Raised chase view into the 80 degree turn', (4, 4.5, -10), (0, 0.5, 10), dict(review_node=124, review_speed=22), freeze=1.0))
    s.append(chase('cloister_cut', 'Cloister cut', 'Cloister cut corridor', 'Behind and above the kart in the corridor', (2.5, 3.2, -9), (0, 0.8, 10), dict(review_route='cloister_cut:6', review_speed=20), freeze=0.8))
    # ruin gap risk jump (node 274) and the bell leap (node 305)
    gr = dict(review_node=268, review_speed=26, review_lane=5.5)
    br = dict(review_node=303, review_speed=26, review_lane=-5.5)
    s.append(chase('gap_front_low', 'Ruin Gap, front low', 'Ruin Gap risk ramp', 'Low front view of the kart flying over the gap', (3.5, -2.8, 11), (0, 0.6, 0), gr, fov=46, freeze=2.1))
    s.append(chase('bonus_gap_rain', 'Ruin Gap in the rain', 'Ruin Gap risk ramp', 'Low front view of the kart flying over the gap (rain)', (3.5, -2.8, 11), (0, 0.6, 0), gr, fov=46, freeze=2.1, weather='rain', preroll=14))
    s.append(chase('gap_side', 'Ruin Gap, side', 'Ruin Gap risk ramp', 'Side view over the gap', (10.5, -2.4, 3.5), (0, 0.4, 1.5), gr, fov=44, freeze=2.1))
    s.append(chase('gap_side_r', 'Ruin Gap, side right', 'Ruin Gap risk ramp', 'Side view over the gap', (-10.5, -2.4, 3.5), (0, 0.4, 1.5), gr, fov=44, freeze=2.1))
    s.append(chase('bell_front_low', 'Bell Leap, front low', 'Bell Tower risk leap', 'Low front view of the leap', (3.5, -6.8, 11), (0, 0.6, 0), br, fov=46, freeze=1.4))
    s.append(chase('bell_side', 'Bell Leap, side', 'Bell Tower risk leap', 'Side view of the leap', (10.5, -6.0, 3.5), (0, 0.4, 1.5), br, fov=44, freeze=1.4))
    s.append(chase('bell_side_r', 'Bell Leap, side right', 'Bell Tower risk leap', 'Side view of the leap', (-10.5, -6.0, 3.5), (0, 0.4, 1.5), br, fov=44, freeze=1.4))
    s.append(chase('bell_wide_a', 'Bell Leap, wide', 'Bell Tower risk leap', 'Wide low view of the leap with the bell tower', (7, -5.0, 15), (0, -2.8, 0), br, fov=64, freeze=1.4))
    s.append(chase('bell_wide_b', 'Bell Leap, wide right', 'Bell Tower risk leap', 'Wide low view of the leap with the bell tower', (-8, -5.0, 14), (0, -2.8, 0), br, fov=64, freeze=1.4))
    s.append(chase('bell_high', 'Bell Leap, raised', 'Bell Tower risk leap', 'Raised view of the kart leaving the deck', (4, 1.5, -12), (0, -4.0, 6), br, fov=60, freeze=1.4))
    s.append(chase('gallery_jump', 'Broken Gallery kicker', 'Broken Gallery shortcut kicker', 'Low view of the kart on the broken bridge jump', (8, -7.0, 8), (0, 0.4, 0), dict(review_route='broken_gallery:0', review_speed=20), fov=50, freeze=3.0))
    s.append(chase('gallery_jump_front', 'Broken Gallery kicker, front', 'Broken Gallery shortcut kicker', 'Front view of the kart flying over the broken span', (3.5, -6.5, 11), (0, 0.5, 0), dict(review_route='broken_gallery:0', review_speed=20), fov=46, freeze=3.0))
    j112 = L.node(112)
    s.append(shot('gargoyle', 'Gargoyle jets', 'South Transept gargoyle jets', 'Low front view into the gargoyle jets',
                  spec(frame(j112, back=-14, side=3, up=1.8), look_at(j112, ahead=0, side=0, up=2.5), fov=56, freeze=1.2),
                  review=dict(review_node=104, review_speed=14, review_clock='1.5')))
    s.append(chase('bell_pendulum', 'Bell pendulum', 'Bell Tower swinging bell', 'Chase view under the swinging bell beam', (4, 3, -11), (0, 3.0, 12), dict(review_node=287, review_speed=18, review_clock='0.8'), freeze=1.0))
    s.append(chase('final_nave', 'Final Nave', 'Final Nave downhill run', 'Low chase view down the long descent', (3, 2.0, -9), (0, 1.0, 14), dict(review_node=345, review_speed=28), freeze=0.8, fov=62))
    s.append(shot('bell_tower_landmark', 'Bell Tower', 'Bell Tower seen from the final nave', 'Wide landscape shot',
                  spec((372, 6, 30), (356, 24, -57), fov=55, freeze=0.8), review=dict(review_node=330, review_speed=22)))
    s.append(shot('bell_tower_landmark_b', 'Bell Tower b', 'Bell Tower seen from the final nave', 'Wide landscape shot',
                  spec((290, 5, -120), (356, 24, -57), fov=55, freeze=0.8), review=dict(review_node=330, review_speed=22)))
    s.append(shot('statue_landmark', 'Cathedral statue', 'Giant statue beside the apse', 'Wide landscape shot',
                  spec((130, 3.5, 410), (171, 14, 461), fov=62, freeze=0.8), review=dict(review_node=84, review_speed=22)))
    return s


def highlights_machine_reign(L):
    s = grid_shots(L, wide_side=-30)
    s.append(pit_shot(L, 40, back=44, side=36, up=28))
    p = pit_shot(L, 46, back=40, side=34, up=26); p['id'] = 'pit_lane_b'; s.append(p)
    p = pit_shot(L, 34, back=30, side=26, up=14); p['id'] = 'pit_lane'; s.append(p)
    s.append(chase('climb_chase', 'Lightning Climb', 'Lightning Climb flank road', 'Raised chase view up the narrow flank road', (-5, 4.5, -12), (0, 0.5, 10), dict(review_node=30, review_speed=22), freeze=0.8))
    s.append(chase('climb_low', 'Lightning Climb, low', 'Lightning Climb flank road', 'Low chase view along the rock wall', (3, 1.8, -8), (0, 1.5, 12), dict(review_node=32, review_speed=22), freeze=0.8, fov=62))
    c45 = L.node(45)
    s.append(shot('arc_coil', 'Arc coil', 'Lightning Climb arc coil', 'Low front view into the arcing coil',
                  spec(frame(c45, back=-16, side=3, up=1.8), look_at(c45, ahead=0, side=0, up=4.0), fov=58, freeze=1.0),
                  review=dict(review_node=38, review_speed=14, review_clock='2.0')))
    s.append(shot('bridge_wide', 'Stormwalk Connector, wide', 'Stormwalk Connector over the lava fall', 'Low wide view up at the broken span',
                  spec((-330, 6, 262), (-290, 24, 215), fov=62, freeze=0.8), review=dict(review_node=52, review_speed=20)))
    br = dict(review_route='broken_bridge:0', review_speed=22)
    s.append(chase('bridge_kicker_front', 'Thunder Drop, front low', 'Thunder Drop', 'Low front view of the kart over the broken span', (3.5, -4.0, 11), (0, 0.6, 0), br, fov=46, freeze=2.95))
    s.append(chase('bridge_kicker_side', 'Thunder Drop, side', 'Thunder Drop', 'Side view over the broken span', (10.5, -3.6, 3.5), (0, 0.4, 1.5), br, fov=44, freeze=2.95))
    s.append(chase('bridge_chase', 'Stormwalk Connector chase', 'Stormwalk Connector road', 'Raised chase view on the bridge road', (4, 4.5, -12), (0, 0.5, 10), dict(review_node=60, review_speed=22), freeze=0.8))
    s.append(chase('cliff_run', 'Cliff Run', 'Cliff Run sweepers', 'Raised outside chase view', (7, 4.0, -11), (0, 0.5, 10), dict(review_node=90, review_speed=26), freeze=0.8))
    s.append(chase('rockfall', 'Rockfall', 'Cliff Run rockfall', 'Low chase view toward the falling rocks', (4, 2.4, -10), (0, 2.0, 12), dict(review_node=92, review_speed=16, review_clock='1.8'), freeze=1.2))
    s.append(chase('forge_hall', 'Furnace hall', 'The Forge furnace hall', 'Chase view between the machines', (3, 2.6, -10), (0, 1.8, 12), dict(review_node=114, review_speed=20, review_clock='1.5'), freeze=0.8, fov=60))
    s.append(chase('furnace_cut', 'Anvil Passage', 'Anvil Passage corridor', 'Behind and above the kart in the cut', (2.5, 3.2, -9), (0, 0.8, 10), dict(review_route='furnace_cut:6', review_speed=20), freeze=0.8))
    s.append(chase('forge_drop', 'Forge Drop', 'Forge Drop steep descent', 'Raised chase view down the steep run', (-3, 5.0, -12), (0, -1.0, 10), dict(review_node=140, review_speed=26), freeze=0.8))
    hr = dict(review_node=183, review_speed=26, review_lane=6.0)
    s.append(chase('hammer_front_low', 'Anvil Hop, front low', 'Anvil Hop risk ramp', 'Low front view of the leap', (3.5, -3.4, 11), (0, 0.6, 0), hr, fov=46, freeze=2.6))
    s.append(chase('hammer_side', 'Anvil Hop, side', 'Anvil Hop risk ramp', 'Side view of the leap', (10.5, -3.0, 3.5), (0, 0.4, 1.5), hr, fov=44, freeze=2.6))
    s.append(chase('hammer_press', 'Hammer presses', 'The Hammer press gauntlet', 'Low chase view toward the hammers', (4, 2.4, -10), (0, 2.0, 12), dict(review_node=161, review_speed=16, review_clock='1.5'), freeze=1.2))
    s.append(chase('tunnel_cut', 'Maintenance tunnel', 'Maintenance tunnel shortcut', 'Behind the kart in the tunnel', (2.2, 2.2, -8), (0, 1.0, 10), dict(review_route='maintenance_cut:4', review_speed=18), freeze=0.8, fov=60))
    s.append(chase('tunnel_hairpin', 'Tunnel hairpin', 'Hairpin beside the maintenance tunnel', 'Raised outside view into the hairpin', (-12, 7, -8), (4, 0.5, 14), dict(review_node=192, review_speed=22), freeze=1.4))
    s.append(chase('thunder_run', 'Thunder Run', 'Thunder Run S-bends', 'Raised chase view downhill', (4, 3.8, -11), (0, 0.5, 10), dict(review_node=236, review_speed=28), freeze=0.8))
    s.append(chase('bonus_hammer_rain', 'Anvil Hop in heavy rain', 'Anvil Hop risk ramp', 'Low front view of the leap (heavy rain)', (3.5, -3.4, 11), (0, 0.6, 0), hr, fov=46, freeze=2.6, weather='heavy_rain', preroll=14))
    s.append(shot('bonus_portal_rain', 'The Forge portal in heavy rain', 'The Forge portal', 'Low wide view of the portal (heavy rain)',
                  spec((-500, 32, 90), (-541, 36, 49), fov=62, freeze=0.8, preroll=14), review=dict(review_node=104, review_speed=20), weather='heavy_rain'))
    s.append(shot('blast_furnace', 'Blast furnace', 'Blast furnace and crucible', 'Wide landscape shot of the forge complex',
                  spec((-455, 34, -60), (-420, 18, -30), fov=66, freeze=0.8), review=dict(review_node=140, review_speed=20)))
    s.append(shot('forge_portal', 'Forge portal', 'The Forge portal', 'Low wide view of the portal',
                  spec((-500, 32, 90), (-541, 36, 49), fov=62, freeze=0.8), review=dict(review_node=104, review_speed=20)))
    return s


def highlights_frostfire_run(L):
    s = grid_shots(L, wide_side=-30)
    s.append(pit_shot(L, 40, back=44, side=36, up=28))
    p = pit_shot(L, 46, back=40, side=34, up=26); p['id'] = 'pit_lane'; s.append(p)
    p = pit_shot(L, 34, back=30, side=26, up=14); p['id'] = 'pit_lane_c'; s.append(p)
    s.append(chase('fang_chase', 'Frozen Fang', 'Frozen Fang ice pass', 'Raised chase view on the wide ice road', (4, 3.8, -12), (0, 0.5, 12), dict(review_node=28, review_speed=28), freeze=0.8))
    s.append(chase('fang_low', 'Frozen Fang, low', 'Frozen Fang ice pass', 'Low chase view with the frozen waterfalls', (3, 1.8, -9), (0, 2.0, 14), dict(review_node=22, review_speed=28), freeze=0.8, fov=62))
    i47 = L.node(47)
    s.append(shot('icefall_press', 'Falling ice', 'Frozen Fang falling ice blocks', 'Low front view toward the ice-fall blocks',
                  spec(frame(i47, back=-16, side=3, up=1.8), look_at(i47, ahead=0, side=0, up=2.5), fov=56, freeze=1.2),
                  review=dict(review_node=40, review_speed=14, review_clock='5.3')))
    n66 = L.node(66)
    s.append(shot('split_signs', 'High Road or Low Road', 'Split Rune Pass fork', 'Low view of the fork with both road signs',
                  spec(frame(n66, back=-24, side=0, up=3.2), look_at(n66, ahead=4, side=0, up=4.0), fov=60, freeze=1.4),
                  review=dict(review_node=60, review_speed=20)))
    s.append(chase('high_road', 'High Road', 'High Road shortcut bridge', 'Raised chase view on the ledge road', (4, 4.0, -12), (0, 0.5, 10), dict(review_route='high_road:10', review_speed=22), freeze=0.8))
    s.append(chase('rune_pass', 'Split Rune Pass', 'Split Rune Pass', 'Low chase view between the rune posts', (-3.5, 2.0, -9), (0, 1.5, 12), dict(review_node=80, review_speed=24), freeze=0.8, fov=60))
    s.append(shot('dragon_maw_front', 'Dragon\'s Maw', 'Dragon\'s Maw skull gate', 'Low wide view of the skull maw',
                  spec((353, 6, -38), (353, 10, -92), fov=62, freeze=0.8), review=dict(review_node=118, review_speed=20)))
    s.append(chase('dragon_maw_chase', 'Through the Dragon\'s Maw', 'Dragon\'s Maw skull gate', 'Chase view into the maw', (3.5, 2.6, -10), (0, 2.5, 14), dict(review_node=116, review_speed=20), freeze=0.8, fov=64))
    s.append(chase('lava_vents', 'Thermal Vent Sequence', 'Inferno Rift Thermal Vent Sequence', 'Low chase view toward the glowing fields', (4, 2.4, -10), (0, 1.8, 12), dict(review_node=125, review_speed=16, review_clock='5.95'), freeze=1.2))
    s.append(chase('rift_chase', 'Inferno Rift', 'Inferno Rift lava rivers', 'Raised chase view along the lava', (4.5, 4.2, -12), (0, 0.5, 10), dict(review_node=150, review_speed=24), freeze=0.8))
    lr = dict(review_route='hellfire_leap:0', review_speed=24)
    s.append(chase('leap_front_low', 'Frostfire Leap, front low', 'Frostfire Leap over the lava rift', 'Low front view of the kart over the rift', (3.5, -3.0, 11), (0, 0.6, 0), lr, fov=46, freeze=3.4))
    s.append(chase('leap_side', 'Frostfire Leap, side', 'Frostfire Leap over the lava rift', 'Side view over the lava', (10.5, -2.4, 3.5), (0, 0.4, 1.5), lr, fov=44, freeze=3.4))
    s.append(chase('glacier_cut', 'Glacier Cut', 'Glacier Cut crevasse corridor', 'Behind and above the kart in the crevasse', (2.5, 3.2, -9), (0, 0.8, 10), dict(review_route='glacier_cut:6', review_speed=20), freeze=0.8))
    s.append(chase('cinder_drifts', 'Cinder Drifts', 'Inferno Rift Cinder Drifts', 'Low chase view toward the ash on the outside of the basalt bend', (4, 2.4, -10), (0, 1.4, 12), dict(review_node=194, review_speed=14, review_clock='2.6'), freeze=1.2))
    s.append(chase('collapse_chase', 'Frostfire Collapse', 'Frostfire Collapse ice walls beside lava', 'Raised chase view', (4, 4.2, -12), (0, 0.5, 10), dict(review_node=236, review_speed=24), freeze=0.8))
    vr = dict(review_node=277, review_speed=26, review_lane=9.5)
    s.append(chase('valhalla_front_low', 'Glacier Shelf Hop, front low', 'Glacier Shelf Hop over the crevasse', 'Low front view of the kart over the crevasse', (3.5, -1.8, 11), (0, 0.6, 0), vr, fov=46, freeze=2.3))
    s.append(chase('valhalla_side', 'Glacier Shelf Hop, side', 'Glacier Shelf Hop over the crevasse', 'Side view over the crevasse', (10.5, -1.8, 3.5), (0, 0.4, 1.5), vr, fov=44, freeze=2.3))
    s.append(chase('valhalla_descent', 'Valhalla Descent', 'Valhalla Descent', 'Raised chase view down the great descent', (4, 4.0, -12), (0, -0.5, 10), dict(review_node=300, review_speed=28), freeze=0.8))
    s.append(chase('bonus_fang_snow', 'Frozen Fang in heavy snow', 'Frozen Fang ice pass', 'Raised chase view on the wide ice road (heavy snow)', (4, 3.8, -12), (0, 0.5, 12), dict(review_node=28, review_speed=28), freeze=0.8, weather='heavy_snow', preroll=18))
    s.append(chase('bonus_maw_snow', 'Through the Dragon\'s Maw in snow', 'Dragon\'s Maw skull gate', 'Chase view into the maw (snow)', (3.5, 2.6, -10), (0, 2.5, 14), dict(review_node=116, review_speed=20), freeze=0.8, fov=64, weather='snow', preroll=18))
    s.append(chase('bonus_leap_snow', 'Frostfire Leap in heavy snow', 'Frostfire Leap over the lava rift', 'Low front view of the kart over the rift (heavy snow)', (3.5, -3.0, 11), (0, 0.6, 0), lr, fov=46, freeze=3.4, weather='heavy_snow', preroll=18))
    s.append(shot('valhalla_hall', 'Valhalla hall', 'Valhalla summit hall and longship', 'Wide landscape shot of the summit',
                  spec((130, 32, -540), (91, 34, -452), fov=62, freeze=0.8), review=dict(review_node=283, review_speed=20)))
    s.append(shot('volcano', 'Volcano', 'Inferno Rift volcano', 'Wide landscape shot',
                  spec((300, 8, -380), (244, 40, -450), fov=62, freeze=0.8), review=dict(review_node=160, review_speed=20)))
    s.append(shot('icefall_grand', 'Grand icefall', 'Split Rune Pass grand icefall', 'Wide landscape shot',
                  spec((420, 6, 110), (482, 24, 144), fov=62, freeze=0.8), review=dict(review_node=86, review_speed=20)))
    return s
