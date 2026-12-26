-- FireRed engine addresses for live.lua (pret pokefirered; made from its ELF, same places in Gaia, SWSHENG, Radical Red, Unbound)
local E = {}
E.RunTasks = 0x08077578
E.SetPlayerAvatarTransitionFlags = 0x0805bdec
E.StartPlayerAvatarFishAnim = 0x0805cc2c
E.StartPlayerAvatarSummonMonForFieldMoveAnim = 0x0805cb70
E.StartPlayerAvatarVsSeekerAnim = 0x0805cbe8
E.ObjectEventTurn = 0x0805f218
E.ObjectEventSetGraphicsId = 0x0805f060
E.ShowPlayerTrainerCard = 0x0808b698
E.InitRegionMapWithExitCB = 0x080bff50
E.CB2_ReturnToField = 0x080567dc
E.CleanupOverworldWindowsAndTilemaps = 0x080563f0
E.CreateScriptedWildMon = 0x080a029c
E.BattleTransition_StartOnField = 0x080d08b8
E.SetMainCallback2 = 0x08000544
E.CB2_DoHallOfFameScreen = 0x080f1efc
E.PlayerHandleDrawTrainerPic = 0x0803227c
E.ScriptGiveMon = 0x080a011c
E.gPlayerAvatar = 0x02037078
E.gObjectEvents = 0x02036e38
E.gSprites = 0x0202063c
E.gMain = 0x030030f0
E.gSaveBlock1Ptr = 0x03005008
E.gSaveBlock2Ptr = 0x0300500c
E.gPlayerParty = 0x02024284
E.gPlayerPartyCount = 0x02024029
E.LockPlayerFieldControls = 0x08069940
E.UnlockPlayerFieldControls = 0x0806994c
E.gBattlerSpriteIds = 0x02023d44
E.gReceivedRemoteLinkPlayers = 0x03003f64
E.gBattleTypeFlags = 0x02022b4c
E.StartSpriteAnim = 0x0800838c
E.StartScriptedWildBattle = 0x0807f8c4
E.CB2_Overworld = 0x080565b4
E.SeekSpriteAnim = 0x080083c0
E.DoCredits = 0x080f39b4
E.CREDITS = 90                             -- x 5 frames; started from the bedroom they crash after 480, in every older release too
-- state, how the game gets there (an avatar flag or a function), its animation numbers
E.OW = {{"walk", 1, {0, 1, 2, 3, 4, 5, 6, 7, 20, 21, 22, 23}}, {"bike", 2, {0, 1, 2, 3, 4, 5, 6, 7}}, {"surf", 8, {0, 1, 2, 3, 20, 21, 22, 23}},
        {"fish", "StartPlayerAvatarFishAnim", {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11}},
        {"field", "StartPlayerAvatarSummonMonForFieldMoveAnim", {0}}, {"seeker", "StartPlayerAvatarVsSeekerAnim", {0}}}
E.MUGSHOT_BLUE = 16
E.STATES = {{"walk", 1}, {"bike", 2}, {"surf", 8}}      -- player avatar flags
E.DIRS = {{"S", 1}, {"N", 2}, {"W", 3}, {"E", 4}}
local FLAG, VAR = tonumber(os.getenv("PA_FLAG") or "0x4EA"), tonumber(os.getenv("PA_VAR") or "0x40FA")
function E.setChar(id)
    if E.setCharHack then return E.setCharHack(id) end
    local b = emu:read32(E.gSaveBlock1Ptr)
    local f = b + 0xEE0 + (FLAG >> 3)
    local v = emu:read8(f)
    emu:write8(f, id > 0 and (v | 1 << (FLAG & 7)) or (v & ~(1 << (FLAG & 7)) & 0xFF))
    -- in the kits 0 means "the picker is still to come" and 0xFFFF "no character"
    emu:write16(b + 0x1000 + (VAR - 0x4000) * 2, id > 0 and id or tonumber(os.getenv("PA_NONE") or "0xFFFF"))
end
function E.player() return E.gSprites + emu:read8(E.gPlayerAvatar + 4) * 0x44 end
function E.object() return E.gObjectEvents + emu:read8(E.gPlayerAvatar + 5) * 0x24 end
function E.inBattle() return (emu:read8(E.gMain + 0x439) >> 1) & 1 == 1 end
-- the Vs. Seeker used from the bike has pictures of its own
if os.getenv("PA_VSBIKE") == "1" then
    E.OW[#E.OW + 1] = {"vsbike", function(L, set) set(L, 2); L.call(E.StartPlayerAvatarVsSeekerAnim) end, {0}}
end
return E
