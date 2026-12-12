package com.puruhusu.teleportchatfilter.mixin;

import com.puruhusu.teleportchatfilter.TeleportChatFilterState;
import net.minecraft.client.multiplayer.ClientPacketListener;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(ClientPacketListener.class)
public abstract class ClientPacketListenerMixin {
    @Inject(method = "sendChat", at = @At("HEAD"))
    private void teleportchatfilter$trackXaeroChat(final String message, final CallbackInfo ci) {
        TeleportChatFilterState.trackIfXaeroTeleport(message);
    }

    @Inject(method = "sendCommand", at = @At("HEAD"))
    private void teleportchatfilter$trackXaeroCommand(final String command, final CallbackInfo ci) {
        TeleportChatFilterState.trackIfXaeroTeleport(command);
    }

    @Inject(method = "sendUnsignedCommand", at = @At("RETURN"))
    private void teleportchatfilter$trackXaeroUnsignedCommand(
            final String command,
            final CallbackInfoReturnable<Boolean> cir
    ) {
        // MapTeleporter falls back to sendCommand when the unsigned send returns false.
        // Tracking only successful unsigned sends avoids recording the same request twice.
        if (Boolean.TRUE.equals(cir.getReturnValue())) {
            TeleportChatFilterState.trackIfXaeroTeleport(command);
        }
    }
}
