-- Pixel-accurate word wrap for the Credits reader. `measure(text,size)` returns the width in canvas units, so the
-- same code runs against the real label font in the game and against a fake metric in tests. Words wider than the
-- column (URLs, paths, SHA-256 hashes) are broken, never cut or shrunk; nothing is ever dropped.
local L=require "game.ui.credits.layout"
local M={}
local BREAKS="[/%-_%.%?&=,;:]"
-- Byte offset where each UTF-8 character of s ends, so a break never lands inside a multi-byte character.
local function char_ends(s)
    local ends,i,n={},1,#s
    while i<=n do
        local b=s:byte(i)
        i=i+(b<128 and 1 or b<224 and 2 or b<240 and 3 or 4)
        ends[#ends+1]=math.min(i-1,n)
    end
    return ends
end
-- Largest byte count n (on a character boundary) such that s:sub(1,n) fits; at least one character.
local function fit_prefix(s,size,limit,measure)
    local ends=char_ends(s)
    local lo,hi=1,#ends
    while lo<hi do
        local mid=math.floor((lo+hi+1)/2)
        if measure(s:sub(1,ends[mid]),size)<=limit then lo=mid else hi=mid-1 end
    end
    return ends[lo]
end
-- Breaks one over-long token into pieces that each fit. Prefers to break after / - _ . ? & = , ; : when one sits in
-- the back half of the piece; plain strings (hashes) are split into balanced pieces.
function M.split_token(token,size,limit,measure)
    local pieces=M.balanced(token,size,limit,measure)
    if pieces then return pieces end
    pieces={}
    local rest=token
    while rest~="" do
        if measure(rest,size)<=limit then pieces[#pieces+1]=rest;break end
        local n=fit_prefix(rest,size,limit,measure)
        for i=n,math.ceil(n/2),-1 do
            if rest:sub(i,i):match(BREAKS) then n=i;break end
        end
        pieces[#pieces+1]=rest:sub(1,n);rest=rest:sub(n+1)
    end
    return pieces
end
-- Equal-length pieces for a token without break characters; nil when it has some or a piece would not fit.
function M.balanced(token,size,limit,measure)
    if token:find(BREAKS) or token:find("[\128-\255]") then return nil end
    local k=math.ceil(measure(token,size)/limit)
    if k<2 then return {token} end
    local per,pieces=math.ceil(#token/k),{}
    for i=1,#token,per do
        local piece=token:sub(i,i+per-1)
        if measure(piece,size)>limit then return nil end
        pieces[#pieces+1]=piece
    end
    return pieces
end
-- Wrapped lines of `text` at `size` inside `width` (canvas units).
function M.lines(text,size,width,measure)
    local limit=width*L.slack
    local lines,cur={},""
    for word in (text or ""):gmatch("%S+") do
        if measure(word,size)>limit then
            if cur~="" then lines[#lines+1]=cur;cur="" end
            local pieces=M.split_token(word,size,limit,measure)
            for i=1,#pieces-1 do lines[#lines+1]=pieces[i] end
            cur=pieces[#pieces]
        elseif cur=="" then cur=word
        else
            local try=cur.." "..word
            if measure(try,size)>limit then lines[#lines+1]=cur;cur=word else cur=try end
        end
    end
    if cur~="" then lines[#lines+1]=cur end
    return lines
end
return M
