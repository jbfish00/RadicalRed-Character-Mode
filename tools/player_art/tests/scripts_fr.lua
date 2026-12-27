-- what live.lua does in the FireRed-based hacks (see check_live.py for what the records must show)
local M = {}
local K = {A = 0, B = 1, SELECT = 2, START = 3, RIGHT = 4, LEFT = 5, UP = 6, DOWN = 7}

function M.boot(L)      -- new game up to the picker, its first row (no Character Mode), then the bedroom
    local open = nil
    emu:setBreakpoint(function() open = open or L.frame end, tonumber(os.getenv("PA_PICKER")) & ~1)
    while not open do
        emu:addKey(K.A); L.wait(6); emu:clearKey(K.A); L.wait(6)
        emu:addKey(K.START); L.wait(6); emu:clearKey(K.START); L.wait(6)
        assert(L.frame < 60000, "the picker never opened")
    end
    L.wait(120); L.press(K.A, 8); L.wait(600)
    L.shot("room")
    assert(emu:saveStateFile(L.STATE, 31), "savestate")
end

local function load(L)
    assert(emu:loadStateFile(L.STATE, 29), "no savestate " .. tostring(L.STATE))
    L.wait(4)
end

-- another character, and the map drawn anew as after a menu (some hacks load map colours only then; the real picker warps)
local function choose(L, id)
    local E = L.E
    L.cm(id)
    if E.redress then L.call(E.SetPlayerAvatarTransitionFlags, 1); L.wait(4) end     -- CFRU: the picture's number is kept in the object
    L.call(E.CleanupOverworldWindowsAndTilemaps); L.call(E.SetMainCallback2, E.CB2_ReturnToField | 1)
    local t = 0
    L.wait(8)
    while emu:read32(E.gMain + 4) & ~1 ~= E.CB2_Overworld do L.wait(1); t = t + 1; assert(t < 600, "the map did not come back") end
    if E.FadeScreen then L.wait(30); L.call(E.FadeScreen, 0, 0) end          -- expansion: nobody else lights the map again
    L.wait(30)
    L.call(E.LockPlayerFieldControls)
end

local function set(L, flags) L.call(L.E.SetPlayerAvatarTransitionFlags, flags); L.wait(4) end

-- every picture of the sprite's present animations: anims = list of animation numbers. A record's label is
-- "<state>.<image number in the game's own animation list>.<mirrored 0|1>".
local function pictures(L, id, st, anims)
    local E, spr, done = L.E, L.E.player(), {}
    for _, n in ipairs(anims) do
        local cmds, k = emu:read32(emu:read32(spr + 8) + 4 * n), 0
        while true do
            local w = emu:read32(cmds + 4 * k)
            local image, mirror = w & 0xFFFF, w >> 22 & 1
            if image >= 0x8000 then break end
            if not done[image * 2 + mirror] then
                done[image * 2 + mirror] = true
                if k == 0 then L.call(E.StartSpriteAnim, spr, n); L.wait(1) end
                L.call(E.SeekSpriteAnim, spr, k)
                L.watch = st ~= "walk"; L.wait(2); L.watch = false
                L.record(id, st .. "." .. image .. "." .. mirror, spr)
            elseif k == 0 then L.call(E.StartSpriteAnim, spr, n) end
            k = k + 1
            assert(k < 64, "animation without end")
        end
    end
end

function M.ow(L)        -- every state the player has on the map, every picture of every animation
    local E = L.E
    load(L)
    for _, id in ipairs(L.CHARS) do
        choose(L, id)
        for _, st in ipairs(E.OW) do
            if type(st[2]) == "number" then set(L, st[2]) elseif type(st[2]) == "function" then st[2](L, set); L.wait(3) else L.call(E[st[2]], 1); L.wait(3) end
            pictures(L, id, st[1], st[3])
        end
        set(L, 1)
        if E.more then E.more(L, id) end        -- what only this engine shows on the map
    end
    L.log("LATEST " .. tostring(L.max) .. " OVER " .. tostring(L.over or 0) .. " COPIES " .. #L.late)
end

function M.shots(L)     -- the same, as pictures: PA_SHOTS = "id:state,id:state"
    local E = L.E
    load(L)
    for _, id in ipairs(L.CHARS) do
        choose(L, id)
        for _, st in ipairs(E.STATES) do
            set(L, st[2])
            for _, d in ipairs(E.DIRS) do L.call(E.ObjectEventTurn, E.object(), d[2]); L.wait(6); L.shot(id .. "_" .. st[1] .. d[1]) end
        end
        set(L, 1)
        L.call(E.ObjectEventTurn, E.object(), 1); L.wait(2); L.call(E.StartPlayerAvatarFishAnim, 1); L.wait(30); L.shot(id .. "_fishS"); set(L, 1)
        L.call(E.ObjectEventTurn, E.object(), 3); L.wait(2); L.call(E.StartPlayerAvatarFishAnim, 3); L.wait(30); L.shot(id .. "_fishW"); set(L, 1)
        L.call(E.ObjectEventTurn, E.object(), 1); L.wait(2); L.call(E.StartPlayerAvatarSummonMonForFieldMoveAnim); L.wait(14); L.shot(id .. "_field1"); L.wait(24); L.shot(id .. "_field2"); set(L, 1)
    end
end

local function mon(L) L.call(L.E.ScriptGiveMon, tonumber(os.getenv("PA_LEAD") or "1"), 50, 0, 0, 0, 0) end

-- Everything below runs for each character in PA_CHARS from the same savestate. With PA_LINK=1 the game is told it is linked:
-- then the hero has to look as in the original game, so the records are written for character 0 (= no character's picture allowed).
function M.battle(L)    -- a wild battle: the hero's back, every picture of the throw
    local E = L.E
    for _, id in ipairs(L.CHARS) do
        load(L); L.call(E.LockPlayerFieldControls)
        L.cm(0); mon(L)
        assert(emu:read8(E.gPlayerPartyCount) > 0, "no lead")
        L.cm(id)
        L.call(E.CreateScriptedWildMon, 19, 3, 0)
        L.call(E.StartScriptedWildBattle)
        local t, hero, images, last = 0, nil, nil, nil
        L.drawn = not E.WAIT_DRAW
        while not E.inBattle() do L.wait(1); t = t + 1; assert(t < 900, "no battle") end
        L.watch, L.linkBattle = true, L.LINK
        for i = 1, 1200 do
            L.wait(1)
            while not L.drawn do L.wait(1); t = t + 1; assert(t < 1800, "no hero") end
            local s = hero or E.heroSprite and E.heroSprite() or E.gSprites + emu:read8(E.gBattlerSpriteIds) * 0x44
            if hero and (emu:read8(s + 0x3E) & 1 == 0 or emu:read32(s + 0x0C) ~= images) then break end     -- he has left
            if emu:read16(s) >> 14 == 0 and emu:read16(s + 2) >> 14 == 3 and emu:read8(s + 0x3E) & 1 == 1 and L.vram(s):find("[^%z]") then
                hero, images = s, emu:read32(s + 0x0C)
                local pal = emu:readRange(0x05000200 + (emu:read16(s + 4) >> 12) * 32, 32)
                local now = pal .. L.vram(s)
                if now ~= last and (pal:find("[^%z]") or os.getenv("PA_BLACK") == "1") then last = now; L.record(L.LINK and 0 or id, "back", s) end
            end
            if os.getenv("PA_SHOTS") and i % (tonumber(os.getenv("PA_STEP")) or 20) == 0 then L.shot(string.format("%d_battle%04d", id, i)) end
            if i % 40 == 20 and i > 160 then emu:addKey(K.A) elseif i % 40 == 26 then emu:clearKey(K.A) end
            assert(i < 1200, "the hero never left")
        end
        emu:clearKey(K.A)
        L.watch, L.linkBattle = false, false
    end
    L.log("LATEST " .. tostring(L.max) .. " OVER " .. tostring(L.over or 0) .. " COPIES " .. #L.late .. (L.worst and " LINE " .. L.worst or ""))
end

function M.screens(L)   -- trainer card, town map, the picture before an Elite Four battle
    local E = L.E
    for _, id in ipairs(L.CHARS) do
        local rid = L.LINK and 0 or id
        load(L); L.cm(id); if L.LINK then emu:write8(E.gReceivedRemoteLinkPlayers, 1) end
        L.call(E.CleanupOverworldWindowsAndTilemaps); L.call(E.ShowPlayerTrainerCard, E.CB2_ReturnToField | 1)
        L.wait(150); L.shot(rid .. "_" .. id .. "_card")
        if not L.LINK then
            load(L); L.cm(id)
            L.call(E.CleanupOverworldWindowsAndTilemaps); L.call(E.InitRegionMapWithExitCB, E.MAP_FIRST and E.CB2_ReturnToField | 1 or 0, E.CB2_ReturnToField | 1)
            L.wait(200); L.all(rid, "map", 4)
            if os.getenv("PA_SHOTS") then L.shot(id .. "_map") end
        end
        load(L); L.call(E.LockPlayerFieldControls); L.cm(id); if L.LINK then emu:write8(E.gReceivedRemoteLinkPlayers, 1) end
        L.call(E.BattleTransition_StartOnField, E.MUGSHOT_BLUE)
        L.wait(110); L.all(rid, "mugshot", E.MUGTILES or 32)
        if os.getenv("PA_SHOTS") then L.shot(id .. "_mugshot") end
    end
end

function M.fame(L)      -- the Hall of Fame after the League
    local E = L.E
    for _, id in ipairs(L.CHARS) do
        load(L); L.cm(0); mon(L); L.cm(id); if L.LINK then emu:write8(E.gReceivedRemoteLinkPlayers, 1) end
        L.call(E.CleanupOverworldWindowsAndTilemaps); L.call(E.SetMainCallback2, E.CB2_DoHallOfFameScreen | 1)
        L.wait(tonumber(os.getenv("PA_FAMEWAIT") or "1150")); L.all(L.LINK and 0 or id, "fame", 64)
        if os.getenv("PA_SHOTS") then L.shot(id .. "_fame") end
    end
end

function M.credits(L)   -- the end credits: the hero runs or rides by
    local E = L.E
    for _, id in ipairs(L.CHARS) do
        load(L); L.cm(id)
        L.call(E.CleanupOverworldWindowsAndTilemaps)
        if E.DoCredits then L.call(E.DoCredits) else L.call(E.SetMainCallback2, E.CB2_StartCreditsSequence | 1) end
        for i = 1, tonumber(os.getenv("PA_CREDITS") or E.CREDITS or "120") do
            L.wait(5); L.all(id, "credits", 64)
            if os.getenv("PA_SHOTS") and i % 12 == 0 then L.shot(string.format("%d_credits%03d", id, i)) end
        end
    end
end
M.load, M.choose, M.mon = load, choose, mon
return M
