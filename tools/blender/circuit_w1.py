"""Track extras for generated Metal World 1 circuits (everything except the legacy Iron Chorus build).

Uses build.py's cube/cylinder/beam helpers. All features are driven by track.json: finish line, frost grip zones, conveyor belts, hazard warning stripes, elevated piers, service compounds and
authored landmarks. Colours come from the track's optional `palette` through `col(name, default)`.
"""
import bpy, math
from circuit_features import node_frame, CREAM, ORANGE, DARK
from metal_props import place_landmarks, service_hall
from track_geometry import deck_geometry
from deck_piers import under_road
from winter_paint import Ribbon, edge_bed, floe_colors, floes

ICE = (.55, .82, 1.0)
ICE_BASE = (.10, .20, .30)
BELT = (.055, .06, .075)


def node_y(track, node):
    return track['points'][node - 1].get('y', 0)


def lateral(yaw, offset):
    return math.cos(yaw) * offset, -math.sin(yaw) * offset


def frame_of(track, item, along=0.0):
    """(x, z, yaw, y) of a zone/pad/belt: explicit frame (x, z, yaw[, y]) or its node frame; `along` shifts forward."""
    if 'yaw' in item:
        yaw = item['yaw']
        return (item['x'] + math.sin(yaw) * along + math.cos(yaw) * item.get('offset', 0),
                item['z'] + math.cos(yaw) * along - math.sin(yaw) * item.get('offset', 0), yaw, item.get('y', 0))
    x, z, yaw = node_frame(track, item['node'], along, item.get('offset', 0))
    return x, z, yaw, node_y(track, item['node'])


def flat(name, vertices, faces, colors, origin, **surface):
    """One mesh of flat painted faces, given in game coordinates, with one colour per face. It stands at `origin`: the chunk of an object follows from its place."""
    ox, oy, oz = origin
    points = [(x - ox, -(z - oz), y - oy) for x, y, z in vertices]
    turned = []
    for face in faces:                                                           # every face looks up
        area = sum(points[a][0] * points[b][1] - points[b][0] * points[a][1] for a, b in zip(face, face[1:] + face[:1]))
        turned.append(face if area > 0 else face[::-1])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], turned)
    mesh.update()
    layer = mesh.color_attributes.new(name='Color', type='FLOAT_COLOR', domain='CORNER')
    for polygon in mesh.polygons:
        for index in polygon.loop_indices:
            layer.data[index].color = (*colors[polygon.index], 1)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = (ox, -oz, oy)
    for key, value in surface.items():
        obj[key] = value
    return obj


def frost_patch(track, zone, ribbon):
    """The ice of a frost zone (palette.frost_blend): irregular floes with a bright rim (tools/asset_import/winter_paint.py) that begin before the grip changes. Their surface code is satin: they mirror
    the sky and no snow lies on them (lowpoly.fp), so the ice stays blue where the road turns white."""
    pal = track['palette']
    core, light, rim = (tuple(pal[k]) for k in ('frost_core', 'frost_light', 'frost_rail'))
    groups = {}
    for floe in floes(track, zone, ribbon):
        groups.setdefault(floe['node'], []).append(floe)
    for node, members in sorted(groups.items()):
        vertices, faces, colors = [], [], []
        for floe in members:
            base, n = len(vertices), len(floe['outer'])
            vertices += floe['outer'] + floe['inner'] + [floe['middle']]
            for i in range(n):
                k = (i + 1) % n
                faces += [(base + i, base + k, base + n + k, base + n + i), (base + n + i, base + n + k, base + 2 * n)]
            colors += floe_colors(floe, core, light, rim)
        flat('frost-floe', vertices, faces, colors, floe['middle'], surface_response=.75)


def edge_beds(track, ribbon):
    """palette.edge_bed: a dark strip under both edge lines, all the way round (winter_paint.edge_bed). One ribbon per chunk, like the lines themselves (circuit_chunks.assign reads the name)."""
    dark = tuple(track['palette']['edge_bed'])
    for chunk in track['chunks']:
        if chunk['nodes']:
            vertices, faces = edge_bed(track, chunk['nodes'][0], chunk['nodes'][1], ribbon)
            flat('ribbon:' + chunk['id'], vertices, faces, [dark] * len(faces), (0, 0, 0), surface_emissive=True)


def grip_zone_decal(track, zone, cube):
    """Frost grip zone: pale ice plates follow the road node by node, with cool rails and crystalline slashes."""
    pts = track['points']
    for node in range(zone['from'], zone['to'] + 1):
        a, b = pts[node - 1], pts[node % len(pts)]
        length = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        x, z, yaw = node_frame(track, node, length / 2, zone.get('offset', 0))
        y = (a.get('y', 0) + b.get('y', 0)) / 2
        pitch = -math.atan2(b.get('y', 0) - a.get('y', 0), length) if b.get('y', 0) != a.get('y', 0) else 0
        cube('frost-plate', x, y + .035, z, zone['width'], .05, length + .15, ICE_BASE, yaw, pitch)
        for sign in (-1, 1):
            ox, oz = lateral(yaw, sign * (zone['width'] / 2 - .1))
            cube('frost-rail', x + ox, y + .07, z + oz, .14, .04, length + .1, ICE, yaw, pitch)
        if node % 2 == 0:
            for sign in (-1, 1):
                ox, oz = lateral(yaw, sign * zone['width'] * .18)
                cube('frost-slash', x + ox, y + .075, z + oz, zone['width'] * .26, .03, .12, ICE, yaw + sign * .7, pitch)


def conveyor_belt(track, belt, cube):
    """Dark rubber belt with amber direction chevrons; the push itself is gameplay data."""
    x, z, yaw, y = frame_of(track, belt)
    length, width = belt['length'], belt['width']
    cube('conveyor-belt', x, y + .05, z, width, .08, length, BELT, yaw)
    for sign in (-1, 1):
        ox, oz = lateral(yaw, sign * (width / 2 - .12))
        cube('conveyor-rail', x + ox, y + .1, z + oz, .2, .08, length, ORANGE if belt.get('rail') != 'steel' else (.4, .44, .5), yaw)
    rows = max(2, int(length // 2.2))
    for r in range(rows):
        forward = -length / 2 + (r + .5) * length / rows
        cx, cz, _, _ = frame_of(track, belt, forward)
        for sign in (-1, 1):
            ox, oz = lateral(yaw, sign * width * .2)
            cube('conveyor-chevron', cx + ox, y + .1, cz + oz, width * .38, .03, .16, (1, .62, .12), yaw + sign * .5)


def hazard_stripes(track, hazard, cube):
    """Warning stripes on the road where a timed hazard can extend (reads before the telegraph starts)."""
    p = track['points'][hazard['node'] - 1]
    width = p.get('width', track['width'])
    x, z, yaw = node_frame(track, hazard['node'], 0, 0)
    y = node_y(track, hazard['node'])
    reach = min(hazard['reach'], width)
    side = hazard['side']
    length = hazard['length']
    cx, cz, _ = node_frame(track, hazard['node'], 0, side * (width / 2 - reach / 2))
    for k in range(max(2, int(reach // 1.0))):
        t = -reach / 2 + (k + .5) * reach / max(2, int(reach // 1.0))
        ox, oz = lateral(yaw, side * -t)
        cube('hazard-stripe', cx + ox, y + .03, cz + oz, .5, .03, length + .6, (1, .85, .1) if k % 2 == 0 else DARK, yaw)


def finish_line(track, cube, col):
    p = track['points'][0]
    x, z, yaw = node_frame(track, 1, 0, 0)
    y = p.get('y', 0)
    width = p.get('width', track['width'])
    cells = int(width // .9)
    cell = width / cells
    for row in range(2):
        for k in range(cells):
            lx = -width / 2 + (k + .5) * cell
            ox, oz = lateral(yaw, lx)
            fx, fz = math.sin(yaw) * (row - .5) * .9, math.cos(yaw) * (row - .5) * .9
            cube('finish-check', x + ox + fx, y + .03, z + oz + fz, cell, .04, .9, CREAM if (k + row) % 2 else DARK, yaw)


def piers(track, cube, col):
    """Visual supports under elevated runs (purely cosmetic; falling is handled by recovery). No collision, so never one over a road below (tools/asset_import/deck_piers.py)."""
    steel = col('pier', (.18, .2, .26))
    for k, (x, y, z, w, h, d, yaw, pitch) in enumerate(deck_geometry(track)):
        if k % 2 or y < 1.6:
            continue
        top = y - h / 2
        for sign in (-1, 1):
            ox, oz = lateral(yaw, sign * (w / 2 - .9))
            if under_road(track, x + ox, z + oz, top):
                continue
            cube('deck-pier', x + ox, top / 2 - .05, z + oz, 1.1, top + .1, 1.1, steel, yaw)
        cube('deck-fascia', x, top + .12, z, w + .2, .3, d * .96, col('fascia', (.07, .075, .1)), yaw, pitch)


def track_extras(track, cube, cylinder, beam, col):
    finish_line(track, cube, col)
    pal = track.get('palette', {})
    ribbon = Ribbon(track) if pal.get('frost_blend') or pal.get('edge_bed') else None
    for zone in track.get('grip_zones', []):
        if pal.get('frost_blend'):
            frost_patch(track, zone, ribbon)
        else:
            grip_zone_decal(track, zone, cube)
    if pal.get('edge_bed'):
        edge_beds(track, ribbon)
    for belt in track.get('conveyors', []):
        conveyor_belt(track, belt, cube)
    for hazard in ([] if track.get('palette', {}).get('masonry') else track.get('timed_hazards', [])):      # a masonry track paints exact footprints (circuit_masonry.hazard_marks)
        hazard_stripes(track, hazard, cube)
    piers(track, cube, col)
    steel = (.33, .38, .45); light = (.54, .59, .66); amber = (1, .38, .055)
    for n, hall in enumerate(track.get('skyline_compounds', [])):
        service_hall(n, hall, cube, cylinder, beam, steel, light, amber)
    place_landmarks(track)
