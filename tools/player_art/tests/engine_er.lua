-- Elite Redux: made from source too (engine_src.lua: addresses from the ELF), but its screens and names are Emerald's
local dir = os.getenv("PA_ENGINE"):match("^(.*)/[^/]*$")
local E = dofile(dir .. "/engine_src.lua")
E.StartScriptedWildBattle = E.BattleSetup_StartScriptedWildBattle
E.LockPlayerFieldControls = E.ScriptContext2_Enable
E.CreateObjectGraphicsSprite = E.AddPseudoObjectEvent
E.TEMPLATE = {surf = E.gFieldEffectObjectTemplate_SurfBlob, emote = E.sSpriteTemplate_ExclamationQuestionMark, bird = E.gFieldEffectObjectTemplate_Bird}
E.heroSprite = false
function E.setChar(id)                     -- @sb2_char: the character's byte in SaveBlock2, the next one: bit 0 = Character Mode is on
    local a = emu:read32(E.gSaveBlock2Ptr) + E["@sb2_char"]
    emu:write8(a, id); emu:write8(a + 1, id > 0 and (emu:read8(a + 1) | 1) or (emu:read8(a + 1) & 0xFE))
end
function E.exp(mon) return emu:read32(mon + 8) >> 11 end
return E
