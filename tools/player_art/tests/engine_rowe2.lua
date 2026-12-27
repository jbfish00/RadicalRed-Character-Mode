-- R.O.W.E. 2.1.9.1's engine addresses for live.lua (RadicalRed-Character-Mode/tools/player_art/find_fn.py --all)
local E = {}
E.RunTasks = 0x080ef68c
E.SetPlayerAvatarTransitionFlags = 0x080c9d0c
E.SetPlayerAvatarFishing = 0x080cae88
E.SetPlayerAvatarFieldMove = 0x080cae3c
E.SetPlayerAvatarWatering = 0x080caf5c
E.ObjectEventTurn = 0x080cd520
E.ObjectEventSetGraphicsId = 0x080cd344
E.ShowPlayerTrainerCard = 0x08113f88
E.CB2_ReturnToField = 0x080c4188
E.CleanupOverworldWindowsAndTilemaps = 0x080c3d68
E.CreateScriptedWildMon = 0x0814c9e8
E.BattleTransition_StartOnField = 0x081a6114
E.CB2_InitMainMenu = 0x0802fdb8
E.NEWGAME_N, E.NEWGAME_ROLLS = 31, {24, 29, 3, 17, 71, 7}      -- it rolls the outfit; ours stood in the place of one of nine (24, 29)
E.NEWGAME_A = true        -- its menu has only NEW GAME and OPTION without a save on the cartridge: never press down
E.SetMainCallback2 = 0x08000584
E.CB2_DoHallOfFameScreen = 0x081d4a78
E.PlayerHandleDrawTrainerPic = 0x0807a6b4
E.ScriptGiveMon = 0x080e10bc             -- the savestate has a Pokemon already: FlagGet, does nothing
E.gPlayerAvatar = 0x020380d4
E.gObjectEvents = 0x02037c2c
E.gSprites = 0x02020538
E.gMain = 0x03002b90
E.gSaveBlock1Ptr = 0x03004afc
E.gSaveBlock2Ptr = 0x03004b00
E.gPlayerParty = 0x02025128
E.gPlayerPartyCount = 0x02025125
E.LockPlayerFieldControls = 0x080d941c
E.UnlockPlayerFieldControls = 0x080d9428
E.gBattlerSpriteIds = 0x02024d90
E.gReceivedRemoteLinkPlayers = 0x030039f4
E.gBattleTypeFlags = 0x02024b6c
E.gPartnerTrainerId = 0x02039b36
E.StartSpriteAnim = 0x08008464
E.StartScriptedWildBattle = 0x080f7934
E.CB2_Overworld = 0x080c3ef0
E.SeekSpriteAnim = 0x08008498
E.InitRegionMapWithExitCB = 0x081d13d0     -- FieldInitRegionMap(callback)
E.MAP_FIRST = true                         -- .. its callback is the first argument
E.CreateObjectGraphicsSprite = 0x080ccb90
E.DestroySprite = 0x080073a4
E.gFieldEffectArguments = 0x02039b6c
E.FldEff_SurfBlob = 0x081b5d58
E.FldEff_ExclamationMarkIcon = 0x080fb928
E.FldEff_QuestionMarkIcon = 0x080fb968
E.FldEff_NPCFlyOut = 0x08100db8
E.CreateFlyBirdSprite = 0x081012b4
E.StartFlyBirdSwoopDown = 0x08101318
E.ShowWarpArrowSprite = 0x081b4a18
E.SetUpReflection = 0x081b461c
E.UpdateObjectReflectionSprite = 0x081b4834
E.SpriteCallbackDummy = 0x080076e4
E.CB2_LoadCableCar = 0x081b0518
E.CB2_StartCreditsSequence = 0x081d6b5c
E.ShowFrontierMap = 0x08115a4c
E.ShowFrontierPass = 0x081147b8
E.gMapGroups = 0x0883937c
E.WAIT_DRAW = true                         -- the hero's battle sprite is the right one only after PlayerHandleDrawTrainerPic
E.gSpecialVar_0x8004 = 0x02038124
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
E.DoSafariBattle = 0x080f7804
E.gNumSafariBalls = 0x0203b9dc
E.redress = true                           -- the picture's number is kept in the hero's object
function E.setChar(id)                     -- Character Mode's own bytes in the save block: active, character
    local b = emu:read32(E.gSaveBlock1Ptr) + 0x1BC4
    emu:write8(b, id > 0 and (emu:read8(b) | 1) or (emu:read8(b) & 0xFE))
    if id > 0 then emu:write8(b + 1, id - 1) end
end
function E.player() return E.gSprites + emu:read8(E.gPlayerAvatar + 4) * 0x44 end
function E.object() return E.gObjectEvents + emu:read8(E.gPlayerAvatar + 5) * 0x24 end
function E.inBattle() return (emu:read8(E.gMain + 0x439) >> 1) & 1 == 1 end
return E
