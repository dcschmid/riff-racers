-- Intro timeline (seconds, ~7.8 s). sample(t) is pure: it returns what every element should
-- look like at time t, so the screen only applies values and a skip leaves nothing running.
local motion=require "game.ui.common.motion"
local genres=require "game.ui.intro.genres"
local seg,lerp=motion.seg,motion.lerp
local M={
    GENRE_START=.9,GENRE_LEN=.95,COLLAPSE_START=4.7,COLLAPSE_END=5.3,LOGO_AT=5.35,
    UNDERLINE_AT=5.9,TAG_AT=6.4,FADE_AT=7.5,TOTAL=7.8,HINT_AT=1.0,
}
M.GENRE_END=M.GENRE_START+M.GENRE_LEN*#genres.list
local function mix(a,b,t) return {lerp(a[1],b[1],t),lerp(a[2],b[2],t),lerp(a[3],b[3],t)} end
-- flashes (REDUCED STAGE FLASHES): no full-screen flash and no light sweep. REDUCED MOTION (motion.reduced) removes the sweep too, and the slam of the logo and the
-- sideways entry of the genre label; it leaves the flash, which is a brightness change and not a movement.
function M.sample(t,flashes)
    local s={t=t,reveal=1,span=1,logo_mix=0,amp=1,alpha=1,color=genres.cyan,glow=0,flash=0,sweep=nil,
        logo_alpha=0,logo_scale=1.4,logo_kick=0,underline=0,tag=0,fade=seg(t,M.FADE_AT,M.TOTAL),hint=seg(t,M.HINT_AT,M.HINT_AT+.4)}
    if t<M.GENRE_START then
        -- Opening: a few centre bars pulse while the cyan glow comes alive.
        s.phase="open";s.reveal=lerp(.01,.14,seg(t,.1,.8,motion.outcubic));s.span=1
        s.amp=.22*seg(t,.1,.5);s.alpha=seg(t,.1,.4);s.glow=.5*seg(t,.1,.9,motion.inoutsine)
    elseif t<M.GENRE_END then
        local index=math.floor((t-M.GENRE_START)/M.GENRE_LEN)+1
        local def=genres.list[index]
        local lt=t-M.GENRE_START-(index-1)*M.GENRE_LEN
        local previous=index>1 and genres.list[index-1].color or genres.cyan
        s.phase="genre";s.genre=index;s.lt=lt;s.hit=math.exp(-def.decay*lt)
        s.reveal=lerp(.14,1,seg(t,M.GENRE_START,M.GENRE_START+.5,motion.outexpo))
        s.span=.78+.22*motion.outexpo(seg(lt,0,.4))
        s.amp=.35+.65*s.hit;s.color=mix(previous,def.color,seg(lt,0,.12))
        s.glow=.22+.3*s.hit
    elseif t<M.LOGO_AT then
        local c=seg(t,M.COLLAPSE_START,M.COLLAPSE_END)
        s.phase="collapse";s.span=1-motion.inexpo(c)
        s.amp=1-.6*c;s.alpha=1-seg(t,M.COLLAPSE_END-.1,M.LOGO_AT);s.glow=.3+.4*c
        s.color=mix(genres.list[#genres.list].color,genres.cyan,c)
    else
        s.phase="logo";s.logo_mix=1
        s.span=seg(t,5.5,6.3,motion.outcubic);s.amp=.6;s.alpha=.38*seg(t,5.5,5.9);s.glow=.3
    end
    -- Flash and sweep when the collapsed waveform hits the centre.
    if not flashes then s.flash=.35*seg(t,5.28,5.34)*(1-seg(t,5.34,5.62,motion.outquad)) end
    if not flashes and not motion.reduced and t>=5.3 and t<5.75 then s.sweep=seg(t,5.3,5.75,motion.outcubic) end
    -- Logo: scale slams in from 1.4 with overshoot, then a small damped kick.
    if t>=M.LOGO_AT then
        s.logo_alpha=seg(t,M.LOGO_AT,M.LOGO_AT+.12)
        s.logo_scale=lerp(1+motion.travel(.4),1,motion.outback(seg(t,M.LOGO_AT,M.LOGO_AT+.5)))
        local kt=math.max(0,t-M.LOGO_AT-.1)
        s.logo_kick=motion.travel(-6)*math.exp(-kt*9)*math.cos(kt*28)
    end
    s.underline=seg(t,M.UNDERLINE_AT,M.UNDERLINE_AT+.6,motion.outcubic)
    s.tag=seg(t,M.TAG_AT,M.TAG_AT+.6,motion.outcubic)
    return s
end
return M
