package monkey.film.mixin;

import net.minecraft.client.MouseHandler;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

@Mixin(MouseHandler.class)
public interface MouseAccessor {
    @Accessor("xpos") void film$setX(double x);
    @Accessor("ypos") void film$setY(double y);
}
