return {
    id="metal", name="Heavy Metal", track_module="game.worlds.metal.track",
    audio=require "game.content.audio.worlds.iron_chorus",
    handling={speed_multiplier=1.0, grip_multiplier=1.0},
    camera={distance=7.1,speed_distance=.065,height=3.8,follow=8,
        heading_follow=5,look_ahead=4,speed_look=.10,drift_frame=.75,
        base_fov=58,speed_fov=.16,boost_fov=3,fov_follow=5,jump_follow=3},
    -- Opponent personalities: speed factor, optional tactical drifting, per-route usage chance.
    ai={look_ahead=6,speed_look=.34,steering=2,corner_caution=.65,avoidance=1.1,
        personalities={
            {speed=1.12,drift=true,routes={backstage_cut=.25}},                               -- balanced
            {speed=1.0,routes={backstage_cut=.05}},                                           -- safe
            {speed=1.08,drift=true,routes={amp_cut=.8,backstage_cut=.2}},                     -- technical
            {speed=1.18,drift=true,routes={backstage_cut=.85,amp_cut=.3}},                    -- aggressive
            {speed=1.04,routes={backstage_cut=.1}},
        }},
    -- Rewards are claimed per lap and per source: landing/route/zone once, drift per section.
    groove={maximum=100,drift_charge={3,5,7},drift_release={4,7,10},
        minimum_airtime=.45,landing=8,landing_perfect=14,route=22,
        routes={backstage=16,amp=8,step=10},drift_section_cap=30,      -- step: the Backstage Step (Sprint 6 I01-T08), a short jump route
        chain={window=1.8,bonus={3,5,8},cap=16}},
    music={bpm=148,beats_per_section=16,
        sections={"intro","verse","chorus","solo","final_chorus","outro"}},
    environment={sky={.105,.115,.215},lighting=require "game.worlds.metal.lighting",life=require "game.worlds.metal.life",scene_model_url="/circuit/visual#model",
        accent={1,.22,.045},section_energy={intro=.12,verse=.32,chorus=.82,
            solo=.95,final_chorus=1,outro=.28},remix_energy=1.4,
        solo_energy={intro=.65,verse=.55,chorus=.7,solo=1.2,final_chorus=.9,outro=.55},
        gain_pulse=.07},
    remix={enabled=true,name="AMPLIFY",cost=60,duration=4.5,strength=10},
}
