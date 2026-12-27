-- what the engine files of the expansion hacks share: animation lists (Emerald's), Character Mode's two variables, a few readers
return function(E)
    local W, R = {0, 1, 2, 3, 4, 5, 6, 7}, {}
    for n = 0, 39 do R[#R + 1] = n end
    E.WAIT_DRAW = true
    E.MUGSHOT_BLUE = E.MUGSHOT_BLUE or 12
    local function fish(L) L.call(E.ObjectEventSetGraphicsId, E.object(), E.FISH) end
    E.OW = {{"walk", 1, {0, 1, 2, 3, 4, 5, 6, 7, 20, 21, 22, 23}}, {"mach", 2, W}, {"acro", 4, R}, {"surf", 8, {0, 1, 2, 3, 20, 21, 22, 23}}, {"dive", 16, W},
            {"field", "SetPlayerAvatarFieldMove", {0}}, {"fish", fish, {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11}}, {"water", "SetPlayerAvatarWatering", W}}
    E.STATES = {{"walk", 1}, {"mach", 2}, {"acro", 4}, {"surf", 8}, {"dive", 16}}
    E.DIRS = {{"S", 1}, {"N", 2}, {"W", 3}, {"E", 4}}
    E.redress = true                       -- the hero is drawn anew after a change (nothing else reads the variables then)
    function E.var(id, v) emu:write16(emu:read32(E.gSaveBlock1Ptr) + E.VARS + (id - 0x4000) * 2, v) end
    function E.setChar(id)                 -- the kit's variables: who (0xFFFF = nobody), and "Character Mode is on"
        if os.getenv("PA_GENDER") then emu:write8(emu:read32(E.gSaveBlock2Ptr) + 8, tonumber(os.getenv("PA_GENDER"))) end      -- the hero's sex or outfit
        E.var(0x40E2, id > 0 and id or 0xFFFF); E.var(0x40E3, id > 0 and 3 or 0)
    end
    function E.player() return E.gSprites + emu:read8(E.gPlayerAvatar + 4) * 0x44 end
    function E.object() return E.gObjectEvents + emu:read8(E.gPlayerAvatar + 5) * E.OBJECT_SIZE end
    function E.heroSprite() return E.gSprites + emu:read8(emu:read32(E.gBattleStruct) + E.SLIDE_IDS) * 0x44 end     -- trainerSlideSpriteIds[0]
    function E.frontierMap(L)              -- ShowFrontierMap is part of its caller here: the pass is told that the map was chosen
        local p = emu:read32(E.sPassData) + 14
        emu:write8(p, emu:read8(p) & 0xF1 | 2)
        L.call(E.SetMainCallback2, E.CB2_ShowFrontierPassFeature | 1)
    end
    function E.inBattle() return (emu:read8(E.gMain + 0x439) >> 1) & 1 == 1 end
    return E
end
