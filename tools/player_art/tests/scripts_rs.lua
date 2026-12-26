-- Ruby has the same screens as Emerald, without the Frontier Pass and the tag battle (scripts_em.lua)
return dofile(os.getenv("PA_SCRIPTS"):match("^(.*)/[^/]*$") .. "/scripts_em.lua")
