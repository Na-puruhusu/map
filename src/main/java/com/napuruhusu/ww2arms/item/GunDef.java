package com.napuruhusu.ww2arms.item;

import com.napuruhusu.ww2arms.Nation;

/**
 * Definition of one infantry gun.
 *
 * @param id          registry name, also the texture/model name
 * @param nation      owning nation
 * @param ammoId      id of the {@link AmmoDef} this gun consumes
 * @param damage      damage per hit, in half hearts
 * @param cycleTicks  ticks from one shot until the next can be fired (bolt cycling /
 *                    self loading); the "fire" animation clip is exactly this long
 * @param range       maximum hit distance in blocks
 * @param spread      random aim deviation when firing from the hip (0 = perfect)
 * @param magazine    rounds the gun holds
 * @param reloadTicks ticks a full reload takes; the "reload" animation clip is exactly this long
 */
public record GunDef(String id, Nation nation, String ammoId, float damage, int cycleTicks,
                     double range, double spread, int magazine, int reloadTicks) {
}
