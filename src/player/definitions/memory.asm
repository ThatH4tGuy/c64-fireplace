; ============================================================================
;  Memory map
; ============================================================================
;                    cartridge            PRG
;    screen A        $0400                $0400
;    player          $0800                $0801
;    dictionaries    $1400                $1000
;                    $c000 (WALL)
;    screen data     ROM                  $1c00
;    bitmap A        $2000                $2000
;    scene block     $4000                $4000
;    flame frames    ROM                  after the scene block
;    screen B        $5c00                $cc00
;    bitmap B        $6000                $e000
;    switcher        $cf00                -
;
;    $0200-$02ff and $0340-$03ff hold the ground sprites for buffer A.
;
;  Cartridge ROM: bank 0 has the player and the start-up code, then every scene
;  has 6 banks: one with picture, dictionaries and scene block, and five with
;  flame frames. The scenes with a wall have one more, after the first one, for
;  their own player and a larger scene block. See tools/mkcrt.py.
; ============================================================================
SCREEN_A                = $0400
BITMAP_A                = $2000
!ifdef PRG {
SCREEN_B                = $cc00
BITMAP_B                = $e000
VIC_BANK_B              = $c000
DICTIONARIES            = $1000
SCREEN_DATA             = $1c00
} else {
SCREEN_B                = $5c00
BITMAP_B                = $6000
VIC_BANK_B              = $4000
DICTIONARIES            = $1400
DICTIONARIES_2          = $c000         ; WALL: for zones 3-5
PLAYER                  = $0800
PLAYER_RESTART          = PLAYER + 3
SWITCHER                = $cf00

; what is where in the ROM banks
ROM_PLAYER              = $8000
ROM_GROUND_SPRITES      = $9000         ; bank 0
ROM_FRAMES              = $8000
ROM_BITMAP              = $8000         ; first bank of a scene
ROM_SCREEN              = $a000
ROM_COLOURS             = $a400
ROM_DICTIONARIES        = $a800
ROM_DICTIONARIES_2      = $b400         ; WALL
ROM_SCENE_BLOCK_WALL    = $9400         ; WALL: second bank of a scene
ROM_SCENE_BLOCK         = $b400
}
BITMAP_SIZE             = $2000
SCREEN_SIZE             = $0400
DICTIONARIES_SIZE       = $0c00

; Turns the high byte of an address in bitmap A into the one in bitmap B
TO_BITMAP_B             = (BITMAP_A XOR BITMAP_B) >> 8

GROUND_SPRITES_A        = $0200         ; the first four sprites
GROUND_SPRITES_A2       = $0340         ; the other three
FIRST_POINTER_B         = (GROUND_SPRITES_B - VIC_BANK_B) / 64

; ---- the spark, when it is a sprite
!ifdef PRG {
SPARK_SPRITE_A          = $0300
SPARK_SPRITE_B          = GROUND_SPRITES_B + 7 * 64
} else {
SPARK_SPRITE_A          = $3f40         ; comes with the bitmap, for both buffers
SPARK_SPRITE_B          = $7f40
}
SPARK_POINTER_A         = SPARK_SPRITE_A / 64
SPARK_POINTER_B         = (SPARK_SPRITE_B - VIC_BANK_B) / 64

; ---------------------------------------------------------------- scene block
;  Written by the generator (convert/pack.py)
SCENE_BLOCK             = $4000

; Raster splits. The index counts down: number split_count comes first, 1 last.
split_line              = SCENE_BLOCK           ; line of the interrupt
split_control           = SCENE_BLOCK + $40     ; value for VIC_CONTROL
split_colour            = SCENE_BLOCK + $80     ; border colour from the next line on

; One entry per character row of the fire window
row_tables              = SCENE_BLOCK + $c0
row_source_low          = row_tables                        ; offset in the frame data
row_source_high         = row_tables + ROW_TABLE_SIZE
row_target_low          = row_tables + ROW_TABLE_SIZE * 2   ; address in bitmap A
row_target_high         = row_tables + ROW_TABLE_SIZE * 3
row_last_offset         = row_tables + ROW_TABLE_SIZE * 4   ; of the rightmost cell, or $ff
row_start_low           = row_tables + ROW_TABLE_SIZE * 5   ; left edge of the window
row_start_high          = row_tables + ROW_TABLE_SIZE * 6
row_dictionary          = row_tables + ROW_TABLE_SIZE * 7   ; high byte of its address
after_row_tables        = row_tables + ROW_TABLE_SIZE * 8

split_count             = after_row_tables
spark_colours           = after_row_tables + 16             ; by remaining life / 8
ground_sprites_enabled  = after_row_tables + 24             ; value for SPRITE_ENABLE

frame_level             = SCENE_BLOCK + $180    ; brightness of the fire for every frame
recolour_screen_a       = SCENE_BLOCK + $200    ; generated code: animated colours
recolour_screen_b       = SCENE_BLOCK + $203

; ------------------------------------------------------------------ zero page
split_index             = $05
video_frames            = $06           ; since the buffers were swapped
frame_is_ready          = $07           ; the hidden buffer can be shown
hidden_buffer           = $08           ; 0: A, 1: B
frame                   = $09           ; number of the flame frame
row                     = $0a
frame_address           = $0b           ; 2 bytes
random_state            = $0d           ; 2 bytes
target                  = $12           ; 2 bytes
temp                    = $14
scene                   = $15           ; the one that is shown
wanted_scene            = $16           ; the one that has been selected
keys_held               = $17

; Drivers of the animated colours. The generated code reads them, so their
; order has to match painting/colours.py.
fire_level              = $18
light_phase             = $19
candle_level            = $1a           ; 3 bytes, one per candle
eyes_open               = $1d

phase_countdown         = $1e
volume                  = $1f           ; value for FILTER_MODE_VOLUME

; Sparks, one byte for each
spark_x                 = $20
spark_y                 = $28           ; 0: not flying
spark_drift             = $30
spark_life              = $38           ; time left, or time until it starts

; ... in the bitmap: 2 bytes per spark, 12 for buffer A, then 12 for B
spark_address           = $40           ; high byte 0: nothing to put back
spark_background        = $58           ; what was there before

; ... as sprites (uses the same memory)
spark_colour            = $40
spark_x_high_bits       = $46
spark_enable_bits       = $47

candle_countdown        = $70           ; 3 bytes
eyes_countdown          = $73
spark_mask              = $74

FIRST_ZERO_PAGE         = $02           ; cleared at the start
LAST_ZERO_PAGE          = $80
