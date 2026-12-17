package com.napuruhusu.ww2arms.client;

import net.minecraft.client.renderer.BlockEntityWithoutLevelRenderer;
import net.minecraftforge.client.extensions.common.IClientItemExtensions;

/** Client item extension that routes gun rendering to {@link GunBewlr}. Only loaded on the client. */
public final class GunClientExtensions {
    private GunClientExtensions() {
    }

    public static IClientItemExtensions create() {
        return new IClientItemExtensions() {
            @Override
            public BlockEntityWithoutLevelRenderer getCustomRenderer() {
                return GunBewlr.get();
            }
        };
    }
}
