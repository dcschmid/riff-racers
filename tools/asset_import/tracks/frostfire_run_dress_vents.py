"""THE LAVA VENT BYPASS (Sprint 6 F05-T06): the service way beside the lava kettle. One kit module, modelled on the very line of the route (`ff-vent-causeway`: folded basalt columns under the lane, the portal with the name
and the two signal fields, the ice-blue chevrons on the half that is never hot), the kettle on the left (`ff-lava-kettle`, low enough to look over it at the road the bypass comes back to), a lava fall on the right, and on each heat field an
iron plate (`ff-vent-heat`) whose slots (`ff-vent-heat-glow`) glow with the hazard. The flames of the portal (`ff-vent-lamp`) light with their field, the left one for the left half, so the fork already shows which half is hot."""
import math
from layout_life import entry
from layout_props import SIZE
from tracks import frostfire_run_cuts as cuts
from tracks.frostfire_run_dress_cuts import route, side

SIZE.update({'ff-vent-causeway': (17.0, 59.7), 'ff-lava-kettle': (18.0, 29.8), 'ff-vent-heat': (4.0, 8.9)})

ORIGIN = 8                              # the point of the route on which the module stands
KETTLE = (15.5, 0.0)                    # metres to the left of that point and ahead of it
FALL = (-22.0, -8.0)                    # the lava fall, on the far side of the lane: never between the lane and the road it comes back to
LAMPS = {'vent_heat_1': (2.946, 6.61, -23.926), 'vent_heat_2': (-5.162, 6.61, -19.795)}          # the foot of the flames on the board of the portal, in the frame of the module
LAMP_YAW, LAMP_SCALE = math.radians(27.0), 1.55
PLATE_INSET = .2                        # the plate lies 0.2 m nearer to the middle than the field, clear of the kerb at the wall
GLOW_UP = .075                          # the glowing slots above the floor (the iron bars of the plate end at 0.052)


def vents(P, ctx):
    r = route(P, 'lava_vent_bypass')
    a, b = r['points'][ORIGIN - 1], r['points'][ORIGIN]
    yaw, x, y, z = math.atan2(b['x'] - a['x'], b['z'] - a['z']), a['x'], a['y'], a['z']

    def spot(left, ahead):
        px, pz = side(x, z, yaw, left)
        return px + math.sin(yaw) * ahead, pz + math.cos(yaw) * ahead
    P.put('vent_causeway', 'ff-vent-causeway', x, z, yaw, y, spans=True)
    P.occupied.extend((p['x'], p['z'], 9.0) for p in r['points'][2:13])
    kx, kz = spot(*KETTLE)
    P.put('lava_kettle', 'ff-lava-kettle', kx, kz, yaw, 0.0, spans=True)
    P.occupied.extend((*spot(KETTLE[0], KETTLE[1] + d), 11.0) for d in (-6.0, 6.0))
    P.smoke.append((kx, 6.0, kz, 1.6))
    P.sparks.append((kx, 4.0, kz))
    fx, fz = spot(*FALL)
    P.put('vent_lavafall', 'ff-lavafall-b', fx, fz, yaw + math.pi / 2, 0.0, [1.5, 1.2, 1.5], spans=True)
    P.occupied.append((fx, fz, 12.0))
    for h in (h for h in P.track['timed_hazards'] if h.get('route') == cuts.VENTS['id']):
        ident = h['id']
        px, pz = side(h['x'], h['z'], h['yaw'], -h['side'] * PLATE_INSET)
        P.put(f'{ident}_plate', 'ff-vent-heat', px, pz, h['yaw'], h['y'], spans=True)
        lit = dict(type='timed', hazard=ident, fixed=True, lamp=True, glow=True)
        P.hardware.append(entry(ident + '_glow', 'ff-vent-heat-glow', px, round(h['y'] + GLOW_UP, 3), pz, h['yaw'], unlit=True, environment_animation=lit))
        left, up, ahead = LAMPS[ident]
        lx, lz = spot(left, ahead)
        P.hardware.append(entry(ident + '_lamp', 'ff-vent-lamp', lx, round(y + up, 3), lz, yaw + LAMP_YAW, scale=LAMP_SCALE, unlit=True, environment_animation=dict(lit)))
