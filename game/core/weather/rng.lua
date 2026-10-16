-- Seeded random streams for the weather: SplitMix64 (Vigna, public domain), the generator of the "SplitMix64 for Defold" extension,
-- as a pure-Lua port. The extension itself is native C++ (a build-server fetch, and the plain-Lua tests could not load it); the
-- algorithm is three lines, and this port reproduces the reference outputs bit for bit on every platform and Lua version
-- (tests/weather_timeline.lua checks published vectors). It is pure arithmetic on four 16-bit limbs held in doubles: no `bit`
-- library, no 64-bit integers, nothing that Lua 5.1, LuaJIT (Defold desktop) and Lua 5.4 (the tests) treat differently.
-- A stream is its own table: the weather never touches math.random or any gameplay stream. Draws happen when a race timeline is
-- generated, never per frame.
local M={}
local TWO16,TWO32=65536,4294967296
-- 64-bit constants as little-endian 16-bit limbs, from their high and low 32-bit halves.
local function limbs(hi,lo) return {lo%TWO16,math.floor(lo/TWO16),hi%TWO16,math.floor(hi/TWO16)} end
local GAMMA=limbs(0x9E3779B9,0x7F4A7C15)          -- 0x9E3779B97F4A7C15, the golden gamma added every step
local MUL1=limbs(0xBF58476D,0x1CE4E5B9)           -- 0xBF58476D1CE4E5B9
local MUL2=limbs(0x94D049BB,0x133111EB)           -- 0x94D049BB133111EB
-- 4-bit xor table: a 16-bit xor is four lookups, no loop over bits.
local XOR4={}
for a=0,15 do
    for b=0,15 do
        local r,bit,x,y=0,1,a,b
        for _=1,4 do
            local p,q=x%2,y%2
            if p~=q then r=r+bit end
            x=(x-p)/2;y=(y-q)/2;bit=bit*2
        end
        XOR4[a*16+b]=r
    end
end
local function xor16(a,b)
    local r,scale=0,1
    for _=1,4 do
        local p,q=a%16,b%16
        r=r+XOR4[p*16+q]*scale
        a=(a-p)/16;b=(b-q)/16;scale=scale*16
    end
    return r
end
-- x ^ (x >> s) for a 64-bit value in limbs (a table of four numbers), written into out.
local function xor_shift(x,s,out)
    local q=math.floor(s/16)
    local r=s-q*16
    local div,mul=2^r,2^(16-r)
    for k=1,4 do
        local lo=x[k+q] or 0
        local hi=x[k+q+1] or 0
        local shifted=math.floor(lo/div)+(hi%div)*mul
        out[k]=xor16(x[k],shifted)
    end
end
-- (x * m) mod 2^64, limbs.
local function mul64(x,m,out)
    local carry=0
    for k=0,3 do
        local sum=carry
        for i=0,k do sum=sum+x[i+1]*m[k-i+1] end
        local limb=sum%TWO16
        out[k+1]=limb
        carry=(sum-limb)/TWO16
    end
end
local function add64(x,y,out)
    local carry=0
    for k=1,4 do
        local sum=x[k]+y[k]+carry
        local limb=sum%TWO16
        out[k]=limb
        carry=(sum-limb)/TWO16
    end
end
local function load(value,out)
    value=math.floor(math.abs(tonumber(value) or 0))%9007199254740992         -- an integer a double holds exactly (2^53)
    local lo=value%TWO32
    local hi=(value-lo)/TWO32
    out[1],out[2]=lo%TWO16,math.floor(lo/TWO16)
    out[3],out[4]=hi%TWO16,math.floor(hi/TWO16)
end
-- Next 64-bit output as limbs in r.out; advances the state by the golden gamma.
local function step(r)
    local s=r.state
    add64(s,GAMMA,s)
    local t,u=r.t,r.u
    xor_shift(s,30,t)
    mul64(t,MUL1,u)
    xor_shift(u,27,t)
    mul64(t,MUL2,u)
    xor_shift(u,31,r.out)
    return r.out
end
-- A generator whose state IS the seed (Vigna's reference behaviour; what the published test vectors use).
function M.raw(seed)
    local r={state={0,0,0,0},t={0,0,0,0},u={0,0,0,0},out={0,0,0,0}}
    load(seed,r.state)
    return r
end
-- Hash of numbers and strings into 32 bits (Murmur3 finaliser): combines a seed with a track id or a stream name.
local function mul32(a,b)
    local lo=a%65536
    return ((((a-lo)/65536)*b)%65536*65536+lo*b)%TWO32
end
local function xor32(a,b)
    local lo=xor16(a%TWO16,b%TWO16)
    local hi=xor16(math.floor(a/TWO16),math.floor(b/TWO16))
    return hi*TWO16+lo
end
local function mix(h)
    h=xor32(h,math.floor(h/65536))
    h=mul32(h,2246822507)
    h=xor32(h,math.floor(h/8192))
    h=mul32(h,3266489909)
    return xor32(h,math.floor(h/65536))
end
function M.hash(...)
    local h=2166136261
    for _,part in ipairs({...}) do
        if type(part)=="string" then
            for i=1,#part do h=mix((h+part:byte(i))%TWO32) end
        else
            h=mix((h+math.floor(math.abs(tonumber(part) or 0))%TWO32)%TWO32)
        end
    end
    return h
end
-- A stream: `stream` separates independent uses of one seed (scenario choice, event parameters). The seed is hashed by one SplitMix
-- step first, so neighbouring seeds start far apart, then each stream index moves the start by a multiple of the golden gamma.
function M.new(seed,stream)
    local r=M.raw(seed or 0)
    local first=step(r)
    local base={first[1],first[2],first[3],first[4]}
    local offset={0,0,0,0}
    load(stream or 0,offset)
    local scaled={0,0,0,0}
    mul64(offset,GAMMA,scaled)
    local state={0,0,0,0}
    add64(base,scaled,state)
    r.state=state
    return r
end
-- Next value in [0,1): the top 53 bits of the 64-bit output, exactly as the extension's random() computes it.
function M.next(r)
    local o=step(r)
    return (((o[4]*TWO16+o[3])*TWO16+o[2])*32+math.floor(o[1]/2048))/9007199254740992
end
-- The raw 64-bit output as {limb1..limb4} (little-endian 16-bit limbs): for tests against reference vectors.
function M.next64(r)
    local o=step(r)
    return o[1],o[2],o[3],o[4]
end
function M.range(r,low,high) return low+(high-low)*M.next(r) end
-- Deterministic weighted choice: keys are visited in sorted order (pairs order differs between Lua versions).
-- `allowed` may be nil, a set {id=true} or a predicate; returns nil when nothing is allowed.
function M.pick(r,weights,allowed)
    local keys,total={},0
    for id,weight in pairs(weights or {}) do
        local ok=allowed==nil or (type(allowed)=="function" and allowed(id)) or (type(allowed)=="table" and allowed[id])
        if ok and weight>0 then keys[#keys+1]=id;total=total+weight end
    end
    if #keys==0 then return nil end
    table.sort(keys)
    local roll=M.next(r)*total
    for _,id in ipairs(keys) do
        roll=roll-weights[id]
        if roll<0 then return id end
    end
    return keys[#keys]
end
-- A readable weather seed (six digits) derived from the race seed and the track.
function M.weather_seed(race_seed,track_id)
    return M.hash(race_seed or 0,track_id or "","weather")%900000+100000
end
return M
