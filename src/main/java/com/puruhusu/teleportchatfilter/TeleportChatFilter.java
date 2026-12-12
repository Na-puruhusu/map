package com.puruhusu.teleportchatfilter;

import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.config.ModConfig;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;

@Mod(TeleportChatFilter.MOD_ID)
public final class TeleportChatFilter {
    public static final String MOD_ID = "teleportchatfilter";

    public TeleportChatFilter(final FMLJavaModLoadingContext context) {
        context.registerConfig(ModConfig.Type.CLIENT, ClientConfig.SPEC);
    }
}
