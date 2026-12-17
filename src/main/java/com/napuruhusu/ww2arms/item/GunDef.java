package com.napuruhusu.ww2arms.item;

import com.napuruhusu.ww2arms.Nation;

/**
 * Definition of one infantry gun.
 *
 * @param id            registry name, also the texture/model name
 * @param nation        owning nation
 * @param ammoId        id of the {@link AmmoDef} this gun consumes
 * @param damage        damage per hit, in half hearts
 * @param cooldownTicks ticks between shots (20 ticks = 1 second)
 * @param range         maximum hit distance in blocks
 * @param spread        random aim deviation (0 = perfect accuracy)
 */
public record GunDef(String id, Nation nation, String ammoId, float damage, int cooldownTicks,
                     double range, double spread) {
}
