package com.napuruhusu.ww2arms.client;

import com.mojang.blaze3d.systems.RenderSystem;
import com.napuruhusu.ww2arms.ClientConfig;
import com.napuruhusu.ww2arms.Ww2Arms;
import com.napuruhusu.ww2arms.item.GunItem;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.player.Input;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.ComputeFovModifierEvent;
import net.minecraftforge.client.event.InputEvent;
import net.minecraftforge.client.event.MovementInputUpdateEvent;
import net.minecraftforge.client.event.ViewportEvent;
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
            event.register(GunKeys.INSPECT);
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
                Minecraft mc = Minecraft.getInstance();
                ClientGunState.INSTANCE.clientTick(mc);
                CameraEffects.INSTANCE.clientTick(mc);
                AcousticEnvironment.INSTANCE.clientTick(mc);
                BallisticAudio.clientTick(mc);
            }
        }

        /** Spring kicks, strafe lean and aiming sway on top of the normal camera. */
        @SubscribeEvent
        public static void onCameraAngles(ViewportEvent.ComputeCameraAngles event) {
            Minecraft mc = Minecraft.getInstance();
            if (!mc.options.getCameraType().isFirstPerson()) {
                return;
            }
            float[] a = CameraEffects.INSTANCE.frame(mc, (float) event.getPartialTick());
            event.setPitch(event.getPitch() + a[0]);
            event.setYaw(event.getYaw() + a[1]);
            event.setRoll(event.getRoll() + a[2]);
        }

        /** Short FOV pulse on each shot (world view only, the hand projection is separate). */
        @SubscribeEvent
        public static void onComputeFov(ViewportEvent.ComputeFov event) {
            if (event.usedConfiguredFov()) {
                float pulse = CameraEffects.INSTANCE.getFovPulse();
                if (pulse > 0.001F) {
                    event.setFOV(event.getFOV() + pulse);
                }
            }
        }

        /** Walk slower while aiming down the sights. */
        @SubscribeEvent
        public static void onMovementInput(MovementInputUpdateEvent event) {
            Player player = Minecraft.getInstance().player;
            if (player == null || event.getEntity() != player
                    || !(player.getMainHandItem().getItem() instanceof GunItem)
                    || !ClientConfig.SLOW_WHILE_AIMING.get()) {
                return;
            }
            float k = 1F - 0.5F * ClientGunState.INSTANCE.getAdsProgress();
            Input input = event.getInput();
            input.forwardImpulse *= k;
            input.leftImpulse *= k;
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
            event.setCanceled(true); // both hands: the model contains the arms
            if (entry == null) { // no 3D model: draw the flat item, but it can still aim
                if (event.getHand() == InteractionHand.MAIN_HAND) {
                    ClientGunState.INSTANCE.renderFallback(mc, player, player.getMainHandItem(),
                            event.getPoseStack(), event.getMultiBufferSource(), event.getPackedLight(),
                            event.getPartialTick());
                }
                return;
            }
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
            if (event.getOverlay().id().equals(VanillaGuiOverlay.VIGNETTE.id())) {
                drawSuppressionVignette(event.getGuiGraphics(), event.getWindow().getGuiScaledWidth(),
                        event.getWindow().getGuiScaledHeight());
                return;
            }
            if (mc.player != null && mc.player.getMainHandItem().getItem() instanceof GunItem
                    && ClientGunState.INSTANCE.getAdsProgress() > 0.3F
                    && event.getOverlay().id().equals(VanillaGuiOverlay.CROSSHAIR.id())) {
                event.setCanceled(true);
            }
        }

        private static final ResourceLocation VIGNETTE =
                new ResourceLocation(Ww2Arms.MODID, "textures/gui/vignette.png");

        private static void drawSuppressionVignette(GuiGraphics g, int w, int h) {
            float s = CameraEffects.INSTANCE.getSuppression();
            if (s <= 0.01F || !ClientConfig.SUPPRESSION_VIGNETTE.get()) {
                return;
            }
            RenderSystem.enableBlend();
            RenderSystem.defaultBlendFunc();
            g.setColor(1F, 1F, 1F, Math.min(1F, s * 1.1F));
            g.blit(VIGNETTE, 0, 0, 0F, 0F, w, h, w, h);
            g.setColor(1F, 1F, 1F, 1F);
            RenderSystem.disableBlend();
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
