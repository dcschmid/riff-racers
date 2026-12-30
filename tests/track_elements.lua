-- Sprint 5 S5-20: the register of the shortcuts and jumps of the five demo tracks (docs/engineering/gameplay-sprint-5/04-shortcuts-and-jumps.md), pinned against the REAL tracks
-- the runtime builds (track.json -> catalog -> overlay -> runtime.new: routes.prepare, special.prepare and the ramp frames have run). Pure Lua, no engine, no race.
-- It states what exists (and what is missing) so that a changed count, a moved gate or a new element fails here and the register has to be updated with it, and it holds each
-- element to the rules the existing route code already relies on: a jump has a landing strip, the mouth has a gate to wait for, the way back is the main road.
-- Whole races and the engine: tools/validation/track_elements_probe.lua (census), tools/validation/cut_probe.py (engine).
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local catalog = require "game.content.catalog"
local overlay = require "game.core.overlay"
local runtime = require "game.main.runtime"
local harness = require "tests.lap_harness"
local tuning = require "game.core.kart.tuning"
local query = require "game.core.track.query"
local count = 0
local function check(ok, message) count = count + 1; assert(ok, message) end

-- the register as it is in the repository (14 shortcuts, 17 ramps). `missing` names what the plan of two shortcuts and two jumps per track does not find.
-- Sprint 6 I01-T08: Iron Chorus jump B is the BACKSTAGE STEP, a bridge route with its own kicker (step_kicker) beside the forge twist of the Steelworks.
local REGISTER = {
    iron_chorus      = {shortcuts = {"amp_cut", "backstage_cut", "backstage_step"}, ramps = {"speaker_normal", "speaker_risk", "step_kicker"}, route_kickers = {"step_kicker"}, jump_sites = 1,
                        missing = nil},
    razorline_riot   = {shortcuts = {"catwalk_cut", "cutline_alley"}, ramps = {"kicker_normal", "kicker_risk", "cut_kicker"}, route_kickers = {"cut_kicker"}, jump_sites = 1,
                        missing = nil},      -- Sprint 6 R02-T05: CUTLINE ALLEY is the second route (a container corridor), the Catwalk Cut the first
    cathedral_of_ash = {shortcuts = {"cloister_cut", "broken_gallery"}, ramps = {"gap_normal", "gap_risk", "bell_normal", "bell_risk", "gallery_kicker"}, route_kickers = {"gallery_kicker"}, jump_sites = 2,
                        missing = nil},
    machine_reign    = {shortcuts = {"broken_bridge", "furnace_cut", "maintenance_cut"}, ramps = {"hammer_normal", "hammer_risk", "bridge_kicker"}, route_kickers = {"bridge_kicker"}, jump_sites = 1,
                        missing = nil},
    frostfire_run    = {shortcuts = {"high_road", "hellfire_leap", "glacier_cut", "lava_vent_bypass"}, ramps = {"valhalla_normal", "valhalla_risk", "leap_kicker"}, route_kickers = {"leap_kicker"}, jump_sites = 1,
                        missing = nil},
}
-- A race gate sits at the mouth of this route (node of gate 16 = node 195, the entry gate is 17): the road leaves the AI under 5 m between the gate before the entry gate and the mouth,
-- so the plain rule `next_gate == entry_gate` (ai/special.lua) would let it commit only 6 m before the mouth. S5-24 (O-78) made special.think ready one gate earlier for exactly this
-- case (`entry_ready`, pinned in tests/thunderforge_cuts.lua); the track data stay (gate 16 cannot move without falling into the Hammer landing). A human crosses gate 16 first, then the mouth.
-- The High Road (Sprint 6 F05-T15) begins one node behind gate 8 since its start moved up the straight, so that the field no longer crosses the road on the last 20 m before the fork: the same rule of `entry_ready` covers it.
local MOUTH_ON_A_GATE = {maintenance_cut = {gate = 16, window = 5}, high_road = {gate = 8, window = 7}}          -- the gate at the mouth; metres of road between the two, at most

local function build(id)
    local entry = catalog.track(id)
    local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
    return runtime.new(world, entry.runtime, harness.environment(entry.runtime), {difficulty = "headliner", seed = 731}).track, entry
end
local function dist(a, b) return math.sqrt((a.x - b.x) ^ 2 + (a.z - b.z) ^ 2) end
local function set(list) local s = {} for _, v in ipairs(list) do s[v] = true end return s end

local total_routes, total_ramps = 0, 0
for id, want in pairs(REGISTER) do
    local t, entry = build(id)
    local n = #t.points
    local gravity = 9.81 * tuning.gravity_multiplier
    check(#t.checkpoints >= 18 and t.length > 1500, id .. ": the track loads with its gates and a lap of real length")
    -- 1. the register is what the track holds: ids, counts, no stranger
    local have = {}
    for _, r in ipairs(t.shortcuts or {}) do have[#have + 1] = r.id end
    table.sort(have)
    local expect = {table.unpack(want.shortcuts)}
    table.sort(expect)
    check(table.concat(have, ",") == table.concat(expect, ","), id .. ": the shortcuts are " .. table.concat(expect, ",") .. " (found " .. table.concat(have, ",") .. ")")
    -- the entry counts on the route itself: the confirm gate stands wholly beside the road. A gate that reaches onto the asphalt "enters" a kart that only ran wide, and the route it never
    -- took fails with tyre damage (Choir Gallery, C03-T16: 17 karts in seven races; Broken Bridge and High Road until the rework package after it). 0.3 m is less than the edge line.
    for _, r in ipairs(t.shortcuts or {}) do
        local p = r.points[r.confirm_gate or 1]
        local node, _, distance = query.nearest(t, p.x, p.z, p.y)
        local over = ((t.points[node].width or t.width) + r.width) / 2 - distance
        check(r.confirm_gate and over <= .3, id .. ": " .. r.id .. " confirms its entry beside the road (gate " .. tostring(r.confirm_gate) .. string.format(" reaches %.1f m onto it)", over))
    end
    local ramps = {}
    for _, r in ipairs(t.ramps or {}) do ramps[#ramps + 1] = r.id end
    table.sort(ramps)
    local expect_ramps = {table.unpack(want.ramps)}
    table.sort(expect_ramps)
    check(table.concat(ramps, ",") == table.concat(expect_ramps, ","), id .. ": the ramps are " .. table.concat(expect_ramps, ",") .. " (found " .. table.concat(ramps, ",") .. ")")
    total_routes, total_ramps = total_routes + #have, total_ramps + #ramps
    -- 1b. every route pays the Groove its overlay names: the reward key (the route id when there is none) must be a key of `groove.routes`, else the route silently pays the world default
    -- (R02-T06: Razorline's Catwalk Cut was keyed `catwalk_cut` while its reward is `catwalk`, so it paid the default 22 instead of the documented 18).
    local groove = overlay.apply(catalog.world(entry.world_id).config, entry.overlay).groove
    for _, r in ipairs(t.shortcuts or {}) do
        check(groove.routes and groove.routes[r.reward or r.id], id .. ": route " .. r.id .. " has a Groove reward under its key '" .. tostring(r.reward or r.id) .. "'")
    end
    -- 2. a jump site is a normal/risk pair on one node; a route kicker belongs to a route; nothing else
    local sites, kickers = {}, {}
    for _, r in ipairs(t.ramps) do
        if r.route then kickers[r.id] = r
        else
            sites[r.node] = sites[r.node] or {}
            sites[r.node][r.variant] = r
        end
    end
    local site_count = 0
    for node, pair in pairs(sites) do
        site_count = site_count + 1
        check(pair.normal and pair.risk, id .. " node " .. node .. ": a jump site is a safe ramp and a risk ramp")
        check(pair.normal.offset * pair.risk.offset < 0, id .. " node " .. node .. ": the two ramps stand on opposite sides of the road")
        check(pair.normal.width > pair.risk.width and pair.normal.impulse < pair.risk.impulse, id .. " node " .. node .. ": the risk ramp is narrower and stronger")
        -- Iron Chorus Speaker Jump / IRON LEAP (Sprint 6 I01-T07, engine-measured): the free lane between the two ramps runs from -1.5 to +4.0 m, so the road centre
        -- keeps 1.5 m to the flank of the normal ramp (before: 0.25 m, the S5-21 / G01 finding), and continues as the safe bridge beside the pit; the risk ramp fills
        -- the lane from +4.0 m to the road edge and launches over the pit (deck_gaps). A change of offset or width moves these results.
        if id == "iron_chorus" then
            local gap_from, gap_to = pair.normal.offset + pair.normal.width / 2, pair.risk.offset - pair.risk.width / 2
            check(math.abs(gap_from - -1.5) < 1e-6 and math.abs(gap_to - 4.0) < 1e-6, id .. ": the free lane between the ramps runs from -1.5 to +4.0 m (found " .. gap_from .. " to " .. gap_to .. ")")
            check(pair.risk.width == 6.0 and pair.normal.width == 8.5, id .. ": the ramps are 8.5 m (normal) and 6.0 m (risk) wide")
            local pit = t.deck_gaps and t.deck_gaps[1]
            check(pit and pit.ramp == pair.risk.id and math.abs(pit.inner - gap_to) < 1e-6 and pit.from_node == node + 1, id .. ": the Iron Leap pit begins at the lip of the risk ramp and at the edge of the free lane")
            check(pair.risk.ai_hint and pair.risk.ai_hint.min_speed and pair.risk.ai_hint.min_speed >= 15, id .. ": the AI takes the risk ramp only above the speed that clears the pit")
        end
        -- Razorline Kicker (S5-22, engine-measured): ramps 6.2 m (normal, edge at -1.9 m) and 4.4 m (risk, edge at +2.7 m); the free lane (-1.9 to +2.7 m, centre +0.4) is the road reference.
        if id == "razorline_riot" then
            local gap_from, gap_to = pair.normal.offset + pair.normal.width / 2, pair.risk.offset - pair.risk.width / 2
            check(math.abs(gap_from - -1.9) < 1e-6 and math.abs(gap_to - 2.7) < 1e-6, id .. ": the free lane between the ramps runs from -1.9 to +2.7 m (found " .. gap_from .. " to " .. gap_to .. ")")
            check(pair.risk.width == 4.4 and pair.normal.width == 6.2, id .. ": the ramps are 6.2 m (normal) and 4.4 m (risk) wide")
        end
        -- Cathedral Circuit Gap (node 274) and Bell (node 305) jumps (S5-23, engine-measured): both ramps are 8.0 m (normal) and 5.0 m (risk) wide; the free lane between them is 4.0 m wide
        -- (Gap -1.0 to +3.0 m, Bell -3.0 to +1.0 m) and is the road reference of the timing runs (centre +1.0 / -1.0 m).
        if id == "cathedral_of_ash" then
            local lo, hi
            if pair.normal.offset < 0 then lo, hi = pair.normal.offset + pair.normal.width / 2, pair.risk.offset - pair.risk.width / 2
            else lo, hi = pair.risk.offset + pair.risk.width / 2, pair.normal.offset - pair.normal.width / 2 end
            local want_lo = node == 274 and -1.0 or -3.0
            check(math.abs(lo - want_lo) < 1e-6 and math.abs(hi - (want_lo + 4.0)) < 1e-6, id .. " node " .. node .. ": the free lane between the ramps runs from " .. want_lo .. " to " .. (want_lo + 4.0) .. " m (found " .. lo .. " to " .. hi .. ")")
            check(pair.risk.width == 5.0 and pair.normal.width == 8.0, id .. " node " .. node .. ": the ramps are 8.0 m (normal) and 5.0 m (risk) wide")
        end
        -- Thunderforge Hammer (node 188, S5-24, engine-measured): ramps 9.0 m (normal, offset -5.5, edge at -1.0 m) and 5.0 m (risk, offset +6.0, edge at +3.5 m) on a 20 m road; the free lane
        -- (-1.0 to +3.5 m, centre +1.25 m) is the road reference of the timing runs.
        -- Frostfire summit (node 283): the Glacier Shelf Hop (Sprint 6 F05-T08) moved the pair apart on its 24 m road (normal 9.0 m at -6.5, risk 5.0 m at +9.5, over the crevasse): the free lane -2.0 to +7.0 m.
        if id == "machine_reign" or id == "frostfire_run" then
            local want_from, want_to = -1.0, 3.5
            if id == "frostfire_run" then want_from, want_to = -2.0, 7.0 end
            local gap_from, gap_to = pair.normal.offset + pair.normal.width / 2, pair.risk.offset - pair.risk.width / 2
            check(math.abs(gap_from - want_from) < 1e-6 and math.abs(gap_to - want_to) < 1e-6, id .. ": the free lane between the ramps runs from " .. want_from .. " to " .. want_to .. " m (found " .. gap_from .. " to " .. gap_to .. ")")
            check(pair.risk.width == 5.0 and pair.normal.width == 9.0, id .. ": the ramps are 9.0 m (normal) and 5.0 m (risk) wide")
        end
    end
    check(site_count == want.jump_sites, id .. ": " .. want.jump_sites .. " jump site(s) (found " .. site_count .. ")")
    local expected_kickers = set(want.route_kickers)
    for kid in pairs(kickers) do check(expected_kickers[kid], id .. ": " .. kid .. " is a registered route kicker") end
    for kid in pairs(expected_kickers) do check(kickers[kid], id .. ": the registered route kicker " .. kid .. " exists") end
    -- 3. every ramp of the road has a landing strip and the landing can be reached below the kart's maximum speed; every route kicker has a route that flies
    for _, r in ipairs(t.ramps) do
        check(r.frame and r.frame.x and r.length > 0 and r.width > 0 and r.impulse > 0, id .. "/" .. r.id .. ": the ramp has a frame and a size")
        local zone
        for _, z in ipairs(t.landing_zones or {}) do if z.ramp == r.id then zone = z end end
        if r.route then
            check(zone == nil, id .. "/" .. r.id .. ": a route kicker has no landing strip of its own (the route deck is the landing)")
            local route
            for _, s in ipairs(t.shortcuts) do if s.id == r.route then route = s end end
            check(route and route.kind == "bridge", id .. "/" .. r.id .. ": the kicker belongs to a bridge route")
            local air = 0
            for _, p in ipairs(route.points) do if p.air then air = air + 1 end end
            check(air >= 2, id .. "/" .. route.id .. ": the route has an airborne stretch (ramp centre to the lip) and a landing deck")
            check(route.ai_info.jump_speed > 0 and route.ai_info.min_speed >= route.ai_info.jump_speed - 1e-9, id .. "/" .. route.id .. ": the AI knows the speed the jump needs")
        else
            check(zone, id .. "/" .. r.id .. ": the ramp has a landing strip")
            check(zone.node and t.points[zone.node] and zone.finish > zone.start and zone.width > 0, id .. "/" .. zone.id .. ": the landing strip is real")
            check((r.variant == "risk") == (zone.quality == "perfect") and (r.variant == "normal") == (zone.quality == "clean"), id .. "/" .. zone.id .. ": risk lands perfect, safe lands clean")
            check((zone.boost_strength > 0) == (r.variant == "risk"), id .. "/" .. zone.id .. ": only the risk landing pays a boost")
            local p = t.points[zone.node]
            local fr = r.frame
            local disc = r.impulse ^ 2 + 2 * gravity * ((fr.y or 0) + (r.height or 0) - (p.y or 0))
            check(disc >= 0, id .. "/" .. r.id .. ": the jump has a flight")
            local flight = (r.impulse + math.sqrt(disc)) / gravity
            local lx = p.x + math.sin(p.yaw) * zone.start + math.cos(p.yaw) * zone.offset
            local lz = p.z + math.cos(p.yaw) * zone.start - math.sin(p.yaw) * zone.offset
            local launch_x = fr.x + math.sin(fr.yaw) * r.length / 2 + math.cos(fr.yaw) * (r.offset or 0)
            local launch_z = fr.z + math.cos(fr.yaw) * r.length / 2 - math.sin(fr.yaw) * (r.offset or 0)
            local need = math.sqrt((lx - launch_x) ^ 2 + (lz - launch_z) ^ 2) / flight
            check(need <= tuning.maximum_speed - 5, id .. "/" .. r.id .. ": the near edge of the landing strip is reached well below the maximum speed (" .. string.format("%.1f", need) .. " m/s)")
        end
    end
    -- 4. every shortcut: a real mouth and a way back on the main road, shorter than the road it replaces, a gate to wait for, known to the AI
    for _, r in ipairs(t.shortcuts) do
        check(r.entry_gate and r.entry_gate >= 2 and r.entry_gate <= #t.checkpoints, id .. "/" .. r.id .. ": the entry gate is one of the race gates")
        check(r.node >= 1 and r.node <= n and r.exit_node >= 1 and r.exit_node <= n and r.node ~= r.exit_node, id .. "/" .. r.id .. ": entry and exit nodes are on the road")
        local main = (t.points[r.exit_node].distance - t.points[r.node].distance) % t.length
        local length = 0
        for i = 1, #r.points - 1 do length = length + dist(r.points[i], r.points[i + 1]) end
        check(length < main and length > main * .5, id .. "/" .. r.id .. ": the route is shorter than the road it replaces, by geometry, not absurdly (" .. string.format("%.0f of %.0f m", length, main) .. ")")
        local first, last = r.points[1], r.points[#r.points]
        local _, _, d_in = query.nearest(t, first.x, first.z, first.y)
        local _, _, d_out = query.nearest(t, last.x, last.z, last.y)
        check(d_in <= (r.entry_width or r.width) / 2 + (t.width or 12) / 2 and d_out <= (t.width or 12) / 2 + 1, id .. "/" .. r.id .. ": the route starts on the road and returns onto it (" .. string.format("%.1f / %.1f", d_in, d_out) .. " m)")
        check(r.gates and #r.gates == #r.points and r.timeout > 0 and r.exit_strength > 0, id .. "/" .. r.id .. ": gates, timeout and the exit boost are set")
        local info = r.ai_info
        check(info and info.length > 0 and info.gain and info.risk and info.min_speed and info.jump_speed ~= nil, id .. "/" .. r.id .. ": the AI has its numbers for the route")
        check(r.ai_trait or r.id == "amp_cut" or r.id == "backstage_cut", id .. "/" .. r.id .. ": the AI has a trait that decides how often the route is taken")
        local air = 0
        for _, p in ipairs(r.points) do if p.air then air = air + 1 end end
        check((air > 0) == (info.jump_speed > 0), id .. "/" .. r.id .. ": exactly the routes with an airborne stretch ask for a jump speed")
        -- raised decks without a jump: Frostfire's High Road and the Backstage Bridge (Sprint 6 I01-T06: an open deck over a closed pit, `deck_pit`)
        check((r.kind == "bridge") == (air > 0 or r.id == "high_road" or r.deck_pit ~= nil), id .. "/" .. r.id .. ": the bridge routes are the jump routes (and the High Road and Backstage Bridge decks)")
        -- the mouth and the gates: the AI waits for `next_gate == entry_gate` inside route_plan_distance; a gate AT the mouth makes that impossible
        local at_mouth
        for g, c in ipairs(t.checkpoints) do if math.abs((c.node or -99) - r.node) <= 1 then at_mouth = g end end
        -- the window the AI has: the road between the gate before the entry gate and the mouth (the AI plans from 40 m before the mouth, `route_plan_distance`)
        local before = t.checkpoints[r.entry_gate - 1]
        local window = (t.points[r.node].distance - t.points[before.node].distance) % t.length
        if MOUTH_ON_A_GATE[r.id] then
            check(window < MOUTH_ON_A_GATE[r.id].window, id .. "/" .. r.id .. ": the known case leaves the AI a window of under " .. MOUTH_ON_A_GATE[r.id].window .. " m between the gate and the mouth (" .. string.format("%.1f", window) .. " m)")
            check(math.abs(before.node - r.node) <= 1, id .. "/" .. r.id .. ": the gate is one node from the mouth, so the AI is ready one gate earlier (ai/special.lua, entry_ready)")
        else
            check(window >= 10, id .. "/" .. r.id .. ": the AI has at least 10 m between the gate before the entry gate and the mouth (" .. string.format("%.1f", window) .. " m)")
        end
        if MOUTH_ON_A_GATE[r.id] then
            check(at_mouth == MOUTH_ON_A_GATE[r.id].gate, id .. "/" .. r.id .. ": the known mouth-on-a-gate case (O-78) is still gate " .. MOUTH_ON_A_GATE[r.id].gate .. " (if this fails the placement changed: update 04-shortcuts-and-jumps.md and O-78)")
            check(at_mouth == r.entry_gate - 1, id .. "/" .. r.id .. ": it is the gate before the entry gate")
        else
            check(at_mouth == nil, id .. "/" .. r.id .. ": no race gate at the route mouth (gate " .. tostring(at_mouth) .. ")")
        end
        -- the way back: some recovery point lies on the stretch, so a lost kart has a restart
        local recoveries = 0
        for _, rp in ipairs(t.respawns or {}) do if ((rp.node - r.node) % n) <= ((r.exit_node - r.node) % n) then recoveries = recoveries + 1 end end
        check(recoveries >= 1, id .. "/" .. r.id .. ": a recovery point lies on the stretch (" .. recoveries .. ")")
    end
end
check(total_routes == 14 and total_ramps == 17, "the register holds 14 shortcuts and 17 ramps (found " .. total_routes .. " and " .. total_ramps .. ")")
check(not REGISTER.iron_chorus.missing and not REGISTER.razorline_riot.missing and not REGISTER.cathedral_of_ash.missing, "no slot of the register is missing: every plan track has its two shortcuts")

print(string.format("TRACK ELEMENTS PASS: %d assertions (%d shortcuts, %d ramps on 5 tracks)", count, total_routes, total_ramps))
