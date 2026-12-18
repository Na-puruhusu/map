package com.napuruhusu.ww2arms.network;

import com.napuruhusu.ww2arms.Ww2Arms;
import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.simple.SimpleChannel;

public final class ModNetwork {
    private ModNetwork() {
    }

    /** Bump this whenever a packet's format changes. */
    public static final String PROTOCOL_VERSION = "2";

    public static final SimpleChannel CHANNEL = NetworkRegistry.ChannelBuilder
            .named(new ResourceLocation(Ww2Arms.MODID, "main"))
            .networkProtocolVersion(() -> PROTOCOL_VERSION)
            .clientAcceptedVersions(PROTOCOL_VERSION::equals)
            .serverAcceptedVersions(PROTOCOL_VERSION::equals)
            .simpleChannel();

    public static void register() {
        int id = 0;
        CHANNEL.registerMessage(id++, GunInputPacket.class, GunInputPacket::encode,
                GunInputPacket::decode, GunInputPacket::handle);
        CHANNEL.registerMessage(id++, GunShotPacket.class, GunShotPacket::encode,
                GunShotPacket::decode, GunShotPacket::handle);
    }
}
