; ============================================================================
;  The scene, for a PRG. The Makefile copies its parts to these file names.
; ============================================================================
        * = DICTIONARIES
        !binary "build/scene_dict.bin"

        * = SCREEN_DATA
        !binary "build/scene_scr.bin"

        * = BITMAP_A
        !binary "build/scene_bmp.bin"

        * = SCENE_BLOCK
        !binary "build/scene_blk.bin"

        * = FRAME_DATA
        !binary "build/scene_frm.bin"

        * = COLOUR_DATA
        !binary "build/scene_col.bin"

!if HAS_GROUND_SPRITES {
        * = GROUND_SPRITE_DATA
        !binary "build/scene_gnd.bin"
}
