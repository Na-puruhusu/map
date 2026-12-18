package com.napuruhusu.ww2arms.item;

import com.napuruhusu.ww2arms.Nation;

import java.util.List;

/**
 * The single list of infantry weapons and their ammunition.
 * tools/gen_placeholder_assets.py reads the ids from this file, so keep the
 * {@code new AmmoDef("...")} and {@code new GunDef("...")} string literals as they are.
 * Numbers are first-pass placeholders for balancing.
 */
public final class GunDefs {
    private GunDefs() {
    }

    public static final List<AmmoDef> AMMO = List.of(
            new AmmoDef("cartridge_762x63", Nation.USA),          // .30-06 Springfield
            new AmmoDef("cartridge_792x57", Nation.GERMANY),      // 7.92x57mm Mauser
            new AmmoDef("cartridge_762x54r", Nation.USSR),        // 7.62x54mmR
            new AmmoDef("cartridge_303_british", Nation.UK),      // .303 British
            new AmmoDef("cartridge_77x58", Nation.JAPAN),         // 7.7x58mm Arisaka
            new AmmoDef("cartridge_65x52", Nation.ITALY),         // 6.5x52mm Carcano
            new AmmoDef("cartridge_75x54", Nation.FRANCE)         // 7.5x54mm French
    );

    public static final List<GunDef> GUNS = List.of(
            new GunDef("m1_garand", Nation.USA, "cartridge_762x63", 11.0f, 8, 90.0, 0.012, 8, 50),
            new GunDef("kar98k", Nation.GERMANY, "cartridge_792x57", 14.0f, 24, 100.0, 0.006, 5, 60),
            new GunDef("mosin_nagant", Nation.USSR, "cartridge_762x54r", 14.0f, 26, 100.0, 0.007, 5, 64),
            new GunDef("lee_enfield", Nation.UK, "cartridge_303_british", 12.0f, 16, 95.0, 0.008, 10, 70),
            new GunDef("type99_arisaka", Nation.JAPAN, "cartridge_77x58", 14.0f, 25, 100.0, 0.007, 5, 60),
            new GunDef("carcano_m91", Nation.ITALY, "cartridge_65x52", 12.0f, 27, 95.0, 0.009, 6, 62),
            new GunDef("mas36", Nation.FRANCE, "cartridge_75x54", 13.0f, 23, 95.0, 0.008, 5, 60)
    );

    /** Index of a gun in {@link #GUNS}, used on the wire instead of the string id. */
    public static int indexOf(String id) {
        for (int i = 0; i < GUNS.size(); i++) {
            if (GUNS.get(i).id().equals(id)) {
                return i;
            }
        }
        throw new IllegalArgumentException("unknown gun " + id);
    }
}
