; ============================================================================
;  FIREPLACE  -  the player                    (ACME syntax, run from the root)
; ============================================================================
;  Shows the scenes made by the generator. This file only puts the parts in
;  order; every part explains itself at its top.
;
;  Keys: F1 previous scene, F3 next scene, F7 sound on / off
;
;  The same source is built in different ways, selected with switches:
;
;    (none)     cartridge player for study, christmas and camp fire
;    -DWALL=1   cartridge player for one of the fires with a wall behind them,
;               'inside' or 'dark'; each of the two has a build of its own
;    -DPRG=1    program that shows one scene, read from RAM
;    -DNTSC=1   in addition to any of these: for NTSC machines (6567R8)
;
;  How it works: there are two buffers, A and B, each with a bitmap and a
;  screen. The main loop draws the next flame frame into the hidden one. When
;  the time has come, the interrupt swaps them.
; ============================================================================
        !cpu 6510

        !source "src/player/definitions/hardware.asm"
        !source "src/player/definitions/settings.asm"
        !source "src/player/definitions/memory.asm"
        !source "src/player/definitions/macros.asm"

        !source "src/player/start/init.asm"
        !source "src/player/start/scene_loader.asm"
        !source "src/player/picture/main_loop.asm"
        !source "src/player/start/timer_sync.asm"
        !source "src/player/picture/decoder.asm"
        !source "src/player/picture/sparks.asm"
        !source "src/player/interrupt/raster.asm"
        !source "src/player/interrupt/every_frame.asm"
        !source "src/player/interrupt/helpers.asm"
        !source "src/player/start/switcher.asm"
        !source "src/player/data/tables.asm"

code_end
        !if code_end > DICTIONARIES { !error "the player is too long" }

!ifdef PRG {
        !source "src/player/data/prg_data.asm"
}
