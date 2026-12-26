; ============================================================================
;  Settings of this build
; ============================================================================
;  Those that depend on the scene are written by the generator
;  (convert/export.py):
;
;    FRAME_COUNT             flame frames per loop
;    FRAME_DATA              PRG: where they are
;    GROUP_SIZE              bytes for four closely packed frames
;    GROUPS_PER_BANK         WALL: such groups in one ROM bank
;    COLOUR_DATA             PRG: what goes to the colour memory
;    HAS_GROUND_SPRITES      PRG: 1 if sprites continue the ground in the border
;    GROUND_SPRITE_DATA      PRG: where these are
;
;  Only for scenes with a wall; the others use the values further down:
;
;    FIRE_ROWS               height of the fire window in character rows
;    FIRE_X                  its left edge in pixels
;    ROW_TABLE_SIZE          length of the row tables in the scene block
;    VIDEO_FRAMES_PER_FRAME  how long a flame frame stays on the screen
;    SPARK_AREA_X            left edge of the area where sparks rise
;    GROUND_SPRITES_B        address of the ground sprites for buffer B
;    GROUND_COLOUR           their colour
;    SPRITE_SPARKS           1: sparks are sprites, 0: they are in the bitmap
;    SYNC_ON_NEW_PAGE        1: move timer_sync to the start of a page
; ============================================================================
!ifdef PRG {
        !source "build/scene.inc"
} else {
!ifdef WALL {
        !to "build/code7.bin", plain
        !source "build/scene_cart.inc"
} else {
        !to "build/code.bin", plain
FRAME_COUNT             = 90
FRAMES_PER_BANK         = 18
FRAME_SIZE              = 896
GROUND_SPRITES_B        = $4c00
}
}

!ifndef FIRE_ROWS {
FIRE_ROWS               = 14
ROW_TABLE_SIZE          = 16
VIDEO_FRAMES_PER_FRAME  = 3
SPARK_AREA_X            = 24
!ifdef PRG {
GROUND_SPRITES_B        = $c800
}
GROUND_COLOUR           = BROWN
SPRITE_SPARKS           = 0
SYNC_ON_NEW_PAGE        = 0
}

SCENE_COUNT             = 5
SPARK_COUNT             = 6
CANDLE_COUNT            = 3
GROUND_SPRITE_COUNT     = 7
GROUND_SPRITE_LINE      = 250           ; directly below the bitmap
SPARK_AREA_WIDTH        = 84
VIDEO_FRAMES_PER_PHASE  = 6             ; speed of the blinking lights
SOUND_ON                = $1f           ; low-pass filter, full volume

; ---- timing. TIMER_PHASE sets the cycle in which the border colour changes;
;      it has to be in the part of the line that is not visible.
!ifdef NTSC {
CYCLES_PER_LINE         = 65
TIMER_PHASE             = 25
} else {
CYCLES_PER_LINE         = 63
TIMER_PHASE             = 27
}
