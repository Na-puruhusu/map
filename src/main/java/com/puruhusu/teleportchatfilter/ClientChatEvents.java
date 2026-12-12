package com.puruhusu.teleportchatfilter;

import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.ClientChatReceivedEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(
        modid = TeleportChatFilter.MOD_ID,
        bus = Mod.EventBusSubscriber.Bus.FORGE,
        value = Dist.CLIENT
)
public final class ClientChatEvents {
    private ClientChatEvents() {
    }

    @SubscribeEvent
    public static void onChatReceived(final ClientChatReceivedEvent event) {
        if (TeleportChatFilterState.shouldSuppress(event.getMessage())) {
            event.setCanceled(true);
        }
    }
}
