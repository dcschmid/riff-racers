-- Opt-in evidence for the actual engine preference journey; absent in release builds.
local M={}
function M.report(p)
    if require("game.core.build_info").dev_config("racing.settings_probe","0")~="1" then return end
    print("SHELL_PREFERENCES "..json.encode({preferences=p.preferences,master=p.master,music=p.music,sfx=p.sfx,ambience=p.ambience,ui=p.ui,
        fans=p.fans,intro_seen=p.intro_seen,seen_intros=p.seen_intros,assists=p.assists,
        progress={difficulty=p.difficulty,records=p.records,unlocks=p.unlocks,campaign=p.campaign,
            awarded=p.awarded,coop_records=p.coop_records,coop_tours=p.coop_tours}}))
end
return M
