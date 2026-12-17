package com.napuruhusu.ww2arms;

import com.napuruhusu.ww2arms.item.GunItem;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/** Common (client and server) event handlers for guns. */
@Mod.EventBusSubscriber(modid = Ww2Arms.MODID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class GunEvents {
    private GunEvents() {
    }

    /** A rifle in hand must not break blocks: left click is the trigger. */
    @SubscribeEvent
    public static void onLeftClickBlock(PlayerInteractEvent.LeftClickBlock event) {
        if (event.getItemStack().getItem() instanceof GunItem) {
            event.setCanceled(true);
        }
    }
}
