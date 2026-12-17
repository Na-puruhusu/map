package com.napuruhusu.ww2arms.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.napuruhusu.ww2arms.item.GunItem;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.BlockEntityWithoutLevelRenderer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.joml.Quaternionf;

/**
 * Draws the gun model for everything that is not the first person view: inventory slots,
 * dropped items, item frames and the gun in other players' hands (and our own third person).
 * Arms are not drawn, the model is in its rest pose.
 */
public final class GunBewlr extends BlockEntityWithoutLevelRenderer {
    private static GunBewlr instance;

    // Model centre and the point that sits in the hand, in model millimetres.
    private static final float[] CENTER = {0F, -30F, -92F};
    private static final float[] GRIP = {0F, -20F, 110F};

    private GunPose pose;
    private GunModelData poseModel;

    private GunBewlr() {
        super(Minecraft.getInstance().getBlockEntityRenderDispatcher(),
                Minecraft.getInstance().getEntityModels());
    }

    public static GunBewlr get() {
        if (instance == null) {
            instance = new GunBewlr();
        }
        return instance;
    }

    @Override
    public void renderByItem(ItemStack stack, ItemDisplayContext context, PoseStack ps,
                             MultiBufferSource buffers, int light, int overlay) {
        if (!(stack.getItem() instanceof GunItem gun)) {
            return;
        }
        GunAssets.Entry entry = GunAssets.INSTANCE.get(gun.getDef().id(),
                Minecraft.getInstance().getResourceManager());
        if (entry == null) {
            return;
        }
        if (pose == null || poseModel != entry.model) {
            pose = new GunPose(entry.model);
            poseModel = entry.model;
        }
        pose.reset();

        ps.pushPose();
        // The stack origin is the corner of the item's unit cube; move to its centre.
        ps.translate(0.5F, 0.5F, 0.5F);
        float[] anchor = CENTER;
        float scale = 0.001F;
        switch (context) {
            case GUI -> // side view, muzzle pointing up and to the right
                    ps.mulPose(new Quaternionf().rotationZYX(rad(35F), rad(-90F), 0F));
            case FIXED -> // item frame: seen from the other side
                    ps.mulPose(new Quaternionf().rotationZYX(rad(35F), rad(90F), 0F));
            case GROUND -> scale = 0.0006F;
            default -> {
                // Held in a hand: the item frame has +Y forward, +Z up, +X right of the player.
                // Rotating the model by +90 degrees about X puts its muzzle (-Z) forward.
                ps.mulPose(new Quaternionf().rotationX(rad(90F)));
                anchor = GRIP;
            }
        }
        ps.scale(scale, scale, scale);
        ps.translate(-anchor[0], -anchor[1], -anchor[2]);
        GunRenderer.render(ps, buffers, light, entry.model, pose, false);
        ps.popPose();
    }

    private static float rad(float degrees) {
        return (float) Math.toRadians(degrees);
    }
}
