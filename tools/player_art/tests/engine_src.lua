-- live.lua for the ports made from source (pokeemerald-expansion): addresses come from the build's ELF. PA_SYMS = a file with
-- "name value" lines: every symbol the hack's check script wrote there, then its own constants (@name value, see below)
local E, S = {}, {}
for ln in io.lines((assert(os.getenv("PA_SYMS"), "PA_SYMS"))) do
    local n, v = ln:match("^(%S+) (%S+)$")
    if n then S[n] = tonumber(v) end
end
setmetatable(E, {__index = function(_, k) return S[k] end})
E.StartScriptedWildBattle = S.StartScriptedWildBattle or S.BattleSetup_StartScriptedWildBattle
E.InitRegionMapWithExitCB = S.FieldInitRegionMap
E.MAP_FIRST = true                         -- its callback is the first argument
E.WAIT_DRAW = true
E.FRONTIER = {S["@frontier_group"], S["@frontier_num"]}     -- the Battle Frontier's west half
local W, R = {0, 1, 2, 3, 4, 5, 6, 7}, {}
for n = 0, 39 do R[#R + 1] = n end
-- state, how the game gets there (an avatar flag, a function's name or a function), its animation numbers
E.OW = {{"walk", 1, {0, 1, 2, 3, 4, 5, 6, 7, 20, 21, 22, 23}}, {"mach", 2, W}, {"acro", 4, R}, {"surf", 8, {0, 1, 2, 3, 20, 21, 22, 23}}, {"dive", 16, W},
        {"field", "SetPlayerAvatarFieldMove", {0}}, {"fish", "SetPlayerAvatarFishing", {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11}}, {"water", "SetPlayerAvatarWatering", W}}
E.MUGSHOT_BLUE = S["@mugshot"]
E.STATES = {{"walk", 1}, {"mach", 2}, {"acro", 4}, {"surf", 8}, {"dive", 16}}
E.DIRS = {{"S", 1}, {"N", 2}, {"W", 3}, {"E", 4}}
E.StartPlayerAvatarFishAnim = S.SetPlayerAvatarFishing
E.StartPlayerAvatarSummonMonForFieldMoveAnim = S.SetPlayerAvatarFieldMove
function E.setChar(id)                     -- @var_char: 1.. (0 = the picker is still to come), @var_state bit 0: Character Mode is on
    local v = emu:read32(S.gSaveBlock1Ptr) + S["@vars"] - 2 * 0x4000
    emu:write16(v + 2 * S["@var_char"], id > 0 and id or 0xFFFF)
    local a = v + 2 * S["@var_state"]
    local f = emu:read32(S.gSaveBlock1Ptr) + S["@flags"] + (S["@no_battle_light"] >> 3)      -- battles without the time of day
    emu:write8(f, emu:read8(f) | 1 << (S["@no_battle_light"] & 7))
    emu:write16(a, id > 0 and (emu:read16(a) | 1) or (emu:read16(a) & 0xFFFE))
end
function E.heroSprite() return S.gSprites + emu:read8(emu:read32(S.gBattleStruct) + S["@trainer_sprites"]) * 0x44 end       -- battleStruct->trainerSlideSpriteIds
function E.player() return S.gSprites + emu:read8(S.gPlayerAvatar + 4) * 0x44 end
function E.object() return S.gObjectEvents + emu:read8(S.gPlayerAvatar + 5) * 0x24 end
function E.inBattle() return (emu:read8(S.gMain + 0x439) >> 1) & 1 == 1 end
return E
