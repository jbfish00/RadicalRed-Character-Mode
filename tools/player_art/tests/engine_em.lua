-- Emerald engine addresses for live.lua (pret pokeemerald; same places in every hack made from the Emerald binary)
local E = {}
E.RunTasks = 0x080a910c
E.SetPlayerAvatarTransitionFlags = 0x0808b3cc
E.SetPlayerAvatarFishing = 0x0808c15c
E.SetPlayerAvatarFieldMove = 0x0808c114
E.SetPlayerAvatarWatering = 0x0808c228
E.ObjectEventTurn = 0x0808e544
E.ObjectEventSetGraphicsId = 0x0808e3f8
E.ShowPlayerTrainerCard = 0x080c4ddc
E.CB2_ReturnToField = 0x080860c8
E.CleanupOverworldWindowsAndTilemaps = 0x08085d34
E.CreateScriptedWildMon = 0x080f93a0
E.BattleTransition_StartOnField = 0x08145ef4
E.CB2_InitMainMenu = 0x0802f6dc
E.SetMainCallback2 = 0x08000540
E.CB2_DoHallOfFameScreen = 0x08173694
E.PlayerHandleDrawTrainerPic = 0x0805b4f0
E.ScriptGiveMon = 0x080f9244
E.gPlayerAvatar = 0x02037590
E.gObjectEvents = 0x02037350
E.gSprites = 0x02020630
E.gMain = 0x030022c0
E.gSaveBlock1Ptr = 0x03005d8c
E.gSaveBlock2Ptr = 0x03005d90
E.gPlayerParty = 0x020244ec
E.gPlayerPartyCount = 0x020244e9
E.LockPlayerFieldControls = 0x08098e54
E.UnlockPlayerFieldControls = 0x08098e60
E.gBattlerSpriteIds = 0x020241e4
E.gReceivedRemoteLinkPlayers = 0x03003124
E.gBattleTypeFlags = 0x02022fec
E.gPartnerTrainerId = 0x02038bce
E.StartSpriteAnim = 0x080081a8
E.StartScriptedWildBattle = 0x080b08a8
E.CB2_Overworld = 0x08085e5c
E.SeekSpriteAnim = 0x080081dc
E.InitRegionMapWithExitCB = 0x0817018c     -- FieldInitRegionMap(callback)
E.MAP_FIRST = true                         -- .. its callback is the first argument
E.CreateObjectGraphicsSprite = 0x0808dd68
E.DestroySprite = 0x080070e8
E.gFieldEffectArguments = 0x02038c08
E.FldEff_SurfBlob = 0x08155534
E.FldEff_ExclamationMarkIcon = 0x080b4620
E.FldEff_QuestionMarkIcon = 0x080b4658
E.FldEff_NPCFlyOut = 0x080b90cc
E.CreateFlyBirdSprite = 0x080b94c4
E.StartFlyBirdSwoopDown = 0x080b9524
E.ShowWarpArrowSprite = 0x08154298
E.SetUpReflection = 0x08153ed4
E.TEMPLATE = {surf = 0x0850cbc4, emote = 0x085507b4, bird = 0x0850d4a8}
E.UpdateObjectReflectionSprite = 0x081540a8
E.SpriteCallbackDummy = 0x08007428
E.CB2_LoadCableCar = 0x0814fcc8
E.CB2_StartCreditsSequence = 0x08175620
E.ShowFrontierMap = 0x080c6454
E.ShowFrontierPass = 0x080c51c4
E.gMapGroups = 0x08486578
E.WAIT_DRAW = true                         -- the hero's battle sprite is the right one only after PlayerHandleDrawTrainerPic
E.gSpecialVar_0x8004 = 0x020375e0
E.FRONTIER = {26, 4}                       -- map group and number of the Battle Frontier's west half
local W, R = {0, 1, 2, 3, 4, 5, 6, 7}, {}
for n = 0, 39 do R[#R + 1] = n end
-- state, how the game gets there (an avatar flag, a function's name or a function), its animation numbers
E.OW = {{"walk", 1, {0, 1, 2, 3, 4, 5, 6, 7, 20, 21, 22, 23}}, {"mach", 2, W}, {"acro", 4, R}, {"surf", 8, {0, 1, 2, 3, 20, 21, 22, 23}}, {"dive", 16, W},
        {"field", "SetPlayerAvatarFieldMove", {0}}, {"fish", "SetPlayerAvatarFishing", {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11}}, {"water", "SetPlayerAvatarWatering", W}}
E.MUGSHOT_BLUE = 12                        -- B_TRANSITION_SIDNEY
E.STATES = {{"walk", 1}, {"mach", 2}, {"acro", 4}, {"surf", 8}, {"dive", 16}}
E.DIRS = {{"S", 1}, {"N", 2}, {"W", 3}, {"E", 4}}
E.StartPlayerAvatarFishAnim = E.SetPlayerAvatarFishing
E.StartPlayerAvatarSummonMonForFieldMoveAnim = E.SetPlayerAvatarFieldMove
local FLAG, VAR = tonumber(os.getenv("PA_FLAG") or "0x2B0"), tonumber(os.getenv("PA_VAR") or "0x40FA")
function E.setChar(id)
    local b = emu:read32(E.gSaveBlock1Ptr)
    local f = b + 0x1270 + (FLAG >> 3)
    local v = emu:read8(f)
    emu:write8(f, id > 0 and (v | 1 << (FLAG & 7)) or (v & ~(1 << (FLAG & 7)) & 0xFF))
    -- in the kits 0 means "the picker is still to come" and 0xFFFF "no character"
    emu:write16(b + 0x139C + (VAR - 0x4000) * 2, id > 0 and id or tonumber(os.getenv("PA_NONE") or "0xFFFF"))
end
function E.player() return E.gSprites + emu:read8(E.gPlayerAvatar + 4) * 0x44 end
function E.object() return E.gObjectEvents + emu:read8(E.gPlayerAvatar + 5) * 0x24 end
function E.inBattle() return (emu:read8(E.gMain + 0x439) >> 1) & 1 == 1 end
return E
