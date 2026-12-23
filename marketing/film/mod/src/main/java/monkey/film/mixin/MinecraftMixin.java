package monkey.film.mixin;

import monkey.film.Film;
import net.minecraft.client.Minecraft;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(Minecraft.class)
abstract class MinecraftMixin {
    @Inject(method = "renderFrame(Z)V", at = @At("TAIL"))
    private void film(boolean advance, CallbackInfo ci) {
        Film.afterFrame();
    }
}
