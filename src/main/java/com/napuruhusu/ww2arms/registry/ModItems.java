package com.napuruhusu.ww2arms.registry;

import com.napuruhusu.ww2arms.Ww2Arms;
import com.napuruhusu.ww2arms.item.AmmoDef;
import com.napuruhusu.ww2arms.item.GunDef;
import com.napuruhusu.ww2arms.item.GunDefs;
import com.napuruhusu.ww2arms.item.GunItem;
import net.minecraft.world.item.Item;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

import java.util.LinkedHashMap;
import java.util.Map;

public final class ModItems {
    private ModItems() {
    }

    public static final DeferredRegister<Item> ITEMS =
            DeferredRegister.create(ForgeRegistries.ITEMS, Ww2Arms.MODID);

    /** Ammunition items by id. */
    public static final Map<String, RegistryObject<Item>> AMMO = new LinkedHashMap<>();
    /** Gun items by id. */
    public static final Map<String, RegistryObject<Item>> GUNS = new LinkedHashMap<>();

    // Ammo must be registered before guns because guns look their ammo up by id.
    static {
        for (AmmoDef a : GunDefs.AMMO) {
            AMMO.put(a.id(), ITEMS.register(a.id(), () -> new Item(new Item.Properties())));
        }
        for (GunDef g : GunDefs.GUNS) {
            RegistryObject<Item> ammo = AMMO.get(g.ammoId());
            if (ammo == null) {
                throw new IllegalStateException("Gun " + g.id() + " uses unknown ammo " + g.ammoId());
            }
            GUNS.put(g.id(), ITEMS.register(g.id(),
                    () -> new GunItem(new Item.Properties().stacksTo(1), g, ammo)));
        }
    }
}
