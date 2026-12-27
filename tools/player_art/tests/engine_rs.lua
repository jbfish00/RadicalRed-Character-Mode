-- Ruby engine addresses for live.lua (pret pokeruby; same places in Light Platinum)
local E = {}
local dummy = 0x08001210                   -- SpriteCallbackDummy: a function that does nothing
E.RunTasks = 0x0807abe4
E.SetPlayerAvatarTransitionFlags = 0x08059058
E.SetPlayerAvatarFishing = 0x08059c3c
E.SetPlayerAvatarFieldMove = 0x08059bf4
E.SetPlayerAvatarWatering = 0x08059d08
E.ObjectEventTurn = 0x0805bac0
E.ObjectEventSetGraphicsId = 0x0805b980
E.ShowPlayerTrainerCard = 0x08093110
E.CB2_ReturnToField = 0x080545e4
E.CleanupOverworldWindowsAndTilemaps = dummy        -- Ruby has nothing to give back
E.CreateScriptedWildMon = 0x080c54d0
E.BattleTransition_StartOnField = 0x0811aabc
E.CB2_InitMainMenu = 0x080096f0
E.NEWGAME_N = 110         -- a long speech before "boy or girl?"
E.SetMainCallback2 = 0x080003cc
E.CB2_DoHallOfFameScreen = 0x08141f90
E.PlayerHandleDrawTrainerPic = 0x0802fbb4
E.ScriptGiveMon = 0x080c5374
E.gPlayerAvatar = 0x0202e858
E.gObjectEvents = 0x030048a0
E.gSprites = 0x02020004
E.gMain = 0x03001770
E.gSaveBlock1 = 0x02025734
E.gPlayerParty = 0x03004360
E.gPlayerPartyCount = 0x03004350
E.LockPlayerFieldControls = 0x08065530
E.UnlockPlayerFieldControls = 0x0806553c
E.gBattlerSpriteIds = 0x02024be0
E.gReceivedRemoteLinkPlayers = 0x03002fa4
E.gBattleTypeFlags = 0x020239f8
E.StartSpriteAnim = 0x08001f58
E.StartScriptedWildBattle = 0x08081b3c
E.CB2_Overworld = 0x080543a4
E.SeekSpriteAnim = 0x08001f8c
E.InitRegionMapWithExitCB = 0x0813eeb4     -- FieldInitRegionMap(callback)
E.MAP_FIRST = true
E.CreateObjectGraphicsSprite = 0x0805b390  -- AddPseudoObjectEvent
E.DestroySprite = 0x08000ed0
E.gFieldEffectArguments = 0x0202ff84
E.FldEff_SurfBlob = 0x08127e58
E.FldEff_ExclamationMarkIcon = 0x080847ec
E.FldEff_QuestionMarkIcon = 0x08084824
E.FldEff_NPCFlyOut = 0x08088b68
E.CreateFlyBirdSprite = 0x08088f60
E.StartFlyBirdSwoopDown = 0x08088fc0
E.ShowWarpArrowSprite = 0x08126bc4
E.SetUpReflection = 0x0812680c
E.TEMPLATE = {surf = 0x08374728, emote = 0x0839b510, bird = 0x0837500c}
E.SpriteCallbackDummy = dummy
E.CB2_LoadCableCar = 0x08123244
E.CB2_StartCreditsSequence = 0x081439d0
E.WAIT_DRAW = true
E.gSpecialVar_0x8004 = 0x0202e8cc
local W, R = {0, 1, 2, 3, 4, 5, 6, 7}, {}
for n = 0, 39 do R[#R + 1] = n end
E.OW = {{"walk", 1, {0, 1, 2, 3, 4, 5, 6, 7, 20, 21, 22, 23}}, {"mach", 2, W}, {"acro", 4, R}, {"surf", 8, {0, 1, 2, 3, 20, 21, 22, 23}}, {"dive", 16, W},
        {"field", "SetPlayerAvatarFieldMove", {0}}, {"fish", "SetPlayerAvatarFishing", {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11}}, {"water", "SetPlayerAvatarWatering", W}}
E.MUGSHOT_BLUE = 12                        -- B_TRANSITION_SYDNEY
E.STATES = {{"walk", 1}, {"mach", 2}, {"acro", 4}, {"surf", 8}, {"dive", 16}}
E.DIRS = {{"S", 1}, {"N", 2}, {"W", 3}, {"E", 4}}
E.StartPlayerAvatarFishAnim = E.SetPlayerAvatarFishing
E.StartPlayerAvatarSummonMonForFieldMoveAnim = E.SetPlayerAvatarFieldMove
local FLAG, VAR = tonumber(os.getenv("PA_FLAG")), tonumber(os.getenv("PA_VAR"))
function E.setChar(id)
    local f = E.gSaveBlock1 + 0x1220 + (FLAG >> 3)
    local v = emu:read8(f)
    emu:write8(f, id > 0 and (v | 1 << (FLAG & 7)) or (v & ~(1 << (FLAG & 7)) & 0xFF))
    emu:write16(E.gSaveBlock1 + 0x1340 + (VAR - 0x4000) * 2, id > 0 and id or tonumber(os.getenv("PA_NONE") or "0xFFFF"))
end
function E.player() return E.gSprites + emu:read8(E.gPlayerAvatar + 4) * 0x44 end
function E.object() return E.gObjectEvents + emu:read8(E.gPlayerAvatar + 5) * 0x24 end
function E.inBattle() return (emu:read8(E.gMain + 0x43D) >> 1) & 1 == 1 end
return E
