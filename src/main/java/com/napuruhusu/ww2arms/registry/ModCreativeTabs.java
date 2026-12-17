package com.napuruhusu.ww2arms.registry;

import com.napuruhusu.ww2arms.Nation;
import com.napuruhusu.ww2arms.Ww2Arms;
import com.napuruhusu.ww2arms.item.AmmoDef;
import com.napuruhusu.ww2arms.item.GunDef;
import com.napuruhusu.ww2arms.item.GunDefs;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.RegistryObject;

public final class ModCreativeTabs {
    private ModCreativeTabs() {
    }

    public static final DeferredRegister<CreativeModeTab> TABS =
            DeferredRegister.create(Registries.CREATIVE_MODE_TAB, Ww2Arms.MODID);

    public static final RegistryObject<CreativeModeTab> MAIN = TABS.register("main",
            () -> CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup." + Ww2Arms.MODID + ".main"))
                    .withTabsBefore(CreativeModeTabs.COMBAT)
                    .icon(() -> ModItems.GUNS.get("kar98k").get().getDefaultInstance())
                    .displayItems((parameters, output) -> {
                        // Grouped by nation: guns first, then that nation's ammo.
                        for (Nation nation : Nation.values()) {
                            for (GunDef g : GunDefs.GUNS) {
                                if (g.nation() == nation) {
                                    output.accept(ModItems.GUNS.get(g.id()).get());
                                }
                            }
                            for (AmmoDef a : GunDefs.AMMO) {
                                if (a.nation() == nation) {
                                    output.accept(ModItems.AMMO.get(a.id()).get());
                                }
                            }
                        }
                    })
                    .build());
}
