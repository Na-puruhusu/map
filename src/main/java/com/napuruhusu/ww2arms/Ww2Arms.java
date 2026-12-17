package com.napuruhusu.ww2arms;

import com.napuruhusu.ww2arms.registry.ModCreativeTabs;
import com.napuruhusu.ww2arms.registry.ModItems;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;

/**
 * Mod entry point. Everything here is safe on both client and dedicated server;
 * client-only code (rendering, key input) must live in a separate client package.
 */
@Mod(Ww2Arms.MODID)
public class Ww2Arms {
    /** Must match mod_id in gradle.properties. */
    public static final String MODID = "ww2arms";

    public Ww2Arms() {
        IEventBus modBus = FMLJavaModLoadingContext.get().getModEventBus();
        ModItems.ITEMS.register(modBus);
        ModCreativeTabs.TABS.register(modBus);
    }
}
