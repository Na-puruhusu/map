package com.napuruhusu.ww2arms.client;

import com.napuruhusu.ww2arms.Ww2Arms;
import com.napuruhusu.ww2arms.item.GunItem;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.ComputeFovModifierEvent;
import net.minecraftforge.client.event.InputEvent;
import net.minecraftforge.client.event.RegisterClientReloadListenersEvent;
import net.minecraftforge.client.event.RegisterKeyMappingsEvent;
import net.minecraftforge.client.event.RenderGuiOverlayEvent;
import net.minecraftforge.client.event.RenderHandEvent;
import net.minecraftforge.client.gui.overlay.VanillaGuiOverlay;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/** Client event wiring: input, first person rendering, zoom and HUD. */
public final class ClientEvents {
    private ClientEvents() {
    }

    /** Events on the mod event bus. */
    @Mod.EventBusSubscriber(modid = Ww2Arms.MODID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
    public static final class ModBus {
        private ModBus() {
        }

        @SubscribeEvent
        public static void onRegisterKeys(RegisterKeyMappingsEvent event) {
            event.register(GunKeys.RELOAD);
        }

        @SubscribeEvent
        public static void onRegisterReloadListeners(RegisterClientReloadListenersEvent event) {
            event.registerReloadListener(GunAssets.INSTANCE);
        }
    }

    /** Events on the Forge event bus. */
    @Mod.EventBusSubscriber(modid = Ww2Arms.MODID, bus = Mod.EventBusSubscriber.Bus.FORGE, value = Dist.CLIENT)
    public static final class ForgeBus {
        private ForgeBus() {
        }

        @SubscribeEvent
        public static void onClientTick(TickEvent.ClientTickEvent event) {
            if (event.phase == TickEvent.Phase.END) {
                ClientGunState.INSTANCE.clientTick(Minecraft.getInstance());
            }
        }

        /** Left click = fire, right click is handled as "aim" by polling the key. */
        @SubscribeEvent
        public static void onInteraction(InputEvent.InteractionKeyMappingTriggered event) {
            Minecraft mc = Minecraft.getInstance();
            Player player = mc.player;
            if (player == null || !(player.getMainHandItem().getItem() instanceof GunItem gun)) {
                return;
            }
            if (event.isAttack()) {
                event.setCanceled(true);
                event.setSwingHand(false);
                ClientGunState.INSTANCE.tryFire(mc, player, player.getMainHandItem(), gun);
            } else if (event.isUseItem()) {
                event.setCanceled(true);
                event.setSwingHand(false);
            }
        }

        /** Replace the vanilla hand with the animated gun model. */
        @SubscribeEvent
        public static void onRenderHand(RenderHandEvent event) {
            Minecraft mc = Minecraft.getInstance();
            Player player = mc.player;
            if (player == null || !(player.getMainHandItem().getItem() instanceof GunItem gun)) {
                return;
            }
            GunAssets.Entry entry = GunAssets.INSTANCE.get(gun.getDef().id(), mc.getResourceManager());
            if (entry == null) {
                return; // no 3D model: vanilla draws the normal item
            }
            event.setCanceled(true); // both hands: the model contains the arms
            if (event.getHand() == InteractionHand.MAIN_HAND) {
                ClientGunState.INSTANCE.renderFirstPerson(mc, player, gun, entry, event.getPoseStack(),
                        event.getMultiBufferSource(), event.getPackedLight(), event.getPartialTick());
            }
        }

        /** Zoom the world view while aiming (the hand projection is not affected). */
        @SubscribeEvent
        public static void onFov(ComputeFovModifierEvent event) {
            if (event.getPlayer() == Minecraft.getInstance().player
                    && event.getPlayer().getMainHandItem().getItem() instanceof GunItem) {
                event.setNewFovModifier(event.getNewFovModifier() * ClientGunState.INSTANCE.zoomFactor());
            }
        }

        @SubscribeEvent
        public static void onOverlayPre(RenderGuiOverlayEvent.Pre event) {
            Minecraft mc = Minecraft.getInstance();
            if (mc.player != null && mc.player.getMainHandItem().getItem() instanceof GunItem
                    && ClientGunState.INSTANCE.getAdsProgress() > 0.3F
                    && event.getOverlay().id().equals(VanillaGuiOverlay.CROSSHAIR.id())) {
                event.setCanceled(true);
            }
        }

        /** Magazine and reserve ammo, bottom right. */
        @SubscribeEvent
        public static void onOverlayPost(RenderGuiOverlayEvent.Post event) {
            if (!event.getOverlay().id().equals(VanillaGuiOverlay.HOTBAR.id())) {
                return;
            }
            Minecraft mc = Minecraft.getInstance();
            Player player = mc.player;
            if (player == null || mc.options.hideGui
                    || !(player.getMainHandItem().getItem() instanceof GunItem gun)) {
                return;
            }
            ItemStack stack = player.getMainHandItem();
            int reserve = 0;
            Inventory inv = player.getInventory();
            for (int i = 0; i < inv.getContainerSize(); i++) {
                ItemStack s = inv.getItem(i);
                if (s.is(gun.getAmmoItem())) {
                    reserve += s.getCount();
                }
            }
            GuiGraphics g = event.getGuiGraphics();
            int w = event.getWindow().getGuiScaledWidth();
            int h = event.getWindow().getGuiScaledHeight();
            int rounds = GunItem.getAmmo(stack);
            String text = rounds + " / " + (player.getAbilities().instabuild ? "\u221e" : String.valueOf(reserve));
            int color = rounds == 0 ? 0xFF5555 : 0xFFFFFF;
            g.drawString(mc.font, text, w - 12 - mc.font.width(text), h - 38, color);
            if (ClientGunState.INSTANCE.isReloadingNow(mc, gun.getDef())) {
                Component c = Component.translatable("hud.ww2arms.reloading");
                g.drawString(mc.font, c, w - 12 - mc.font.width(c), h - 50, 0xFFD27F);
            }
        }
    }
}
