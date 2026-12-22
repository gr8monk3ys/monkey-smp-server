package monkey.film.mixin;

import monkey.film.Film;
import net.minecraft.client.Camera;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(Camera.class)
abstract class CameraMixin {
    @Shadow private boolean detached;
    @Shadow protected abstract void setRotation(float yaw, float pitch);
    @Shadow protected abstract void setPosition(double x, double y, double z);

    @Inject(method = "alignWithEntity(F)V", at = @At("TAIL"))
    private void film(float partial, CallbackInfo ci) {
        double[] at = Film.camera();
        if (at == null) return;
        detached = true;
        setRotation((float) at[3], (float) at[4]);
        setPosition(at[0], at[1], at[2]);
    }

    @Inject(method = "calculateFov(F)F", at = @At("HEAD"), cancellable = true)
    private void filmFov(float partial, CallbackInfoReturnable<Float> cir) {
        double[] at = Film.camera();
        if (at != null) cir.setReturnValue((float) at[5]);
    }
}
