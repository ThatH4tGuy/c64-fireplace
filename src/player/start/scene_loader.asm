; ============================================================================
;  Puts a scene into place and starts it
; ============================================================================
!zone load_scene
load_scene
        sei
        lda #PICTURE_OFF        ; while everything is copied
        sta VIC_CONTROL
        lda #BLACK
        sta BORDER_COLOUR
        sta SPRITE_ENABLE       ; 0: no sprites

!ifdef PRG {
; ---------------------------------------- everything is in RAM, but only once
        +copy COLOUR_DATA, COLOUR_MEMORY, SCREEN_SIZE

!if HAS_GROUND_SPRITES and COPY_SPRITES_B_LATER {
        ldx #0                  ; the place is free now
.copy_sprites_to_b
        lda GROUND_SPRITES_A,x
        sta GROUND_SPRITES_B,x
        lda GROUND_SPRITES_A + $100,x
        cpx #<GROUND_SPRITES_A2
        bcc .gap                ; the second part does not start at a full page
        sta GROUND_SPRITES_B + $100 - <GROUND_SPRITES_A2,x
.gap    inx
        bne .copy_sprites_to_b
}
        +copy SCREEN_DATA, SCREEN_A, SCREEN_SIZE
        +copy SCREEN_DATA, SCREEN_B, SCREEN_SIZE
        +copy BITMAP_A, BITMAP_B, BITMAP_SIZE

        ldx #<raster_interrupt  ; these vectors are in the RAM behind bitmap B
        ldy #>raster_interrupt
        stx CPU_IRQ_VECTOR
        sty CPU_IRQ_VECTOR + 1
        ldx #<ignore_interrupt  ; the RESTORE key
        ldy #>ignore_interrupt
        stx CPU_NMI_VECTOR
        sty CPU_NMI_VECTOR + 1
} else {
; -------------------------------------------------------------- from cartridge
        ldx wanted_scene
        stx scene
        lda scene_banks,x
        sta ROM_BANK
        +copy ROM_BITMAP, BITMAP_A, BITMAP_SIZE
        +copy ROM_BITMAP, BITMAP_B, BITMAP_SIZE
        +copy ROM_SCREEN, SCREEN_A, SCREEN_SIZE
        +copy ROM_SCREEN, SCREEN_B, SCREEN_SIZE
        +copy ROM_COLOURS, COLOUR_MEMORY, SCREEN_SIZE
        +copy ROM_DICTIONARIES, DICTIONARIES, DICTIONARIES_SIZE
!ifdef WALL {
        +copy ROM_DICTIONARIES_2, DICTIONARIES_2, DICTIONARIES_SIZE
        ldx scene
        ldy scene_banks,x
        iny
        sty ROM_BANK
        +copy ROM_SCENE_BLOCK_WALL, SCENE_BLOCK, $1a00
} else {
        +copy ROM_SCENE_BLOCK, SCENE_BLOCK, $0c00
}
}

; ------------------------------------------------------------------ variables
        ldx #SPARK_COUNT * 2 * 2 - 1    ; no sparks in either buffer
        lda #0
.clear_spark_addresses
        sta spark_address,x
        dex
        bpl .clear_spark_addresses

        ldx #SPARK_COUNT - 1
.init_spark
        lda #0
        sta spark_y,x
        lda first_spark_delay,x
        sta spark_life,x
        dex
        bpl .init_spark

        lda #0
        sta frame
        sta video_frames
        sta frame_is_ready
        lda #1
        sta hidden_buffer

; -------------------------------------------------------------------- sprites
!if SPRITE_SPARKS {
!ifdef PRG {
        ldx #63
.copy_spark_to_b
        lda SPARK_SPRITE_A,x
        sta SPARK_SPRITE_B,x
        dex
        bpl .copy_spark_to_b
}
        jsr show_ground_sprites
} else {
        ldx #GROUND_SPRITE_COUNT - 1
.set_pointer
        lda ground_pointers_a,x
        sta SCREEN_A + SPRITE_POINTERS,x
        txa
        ora #FIRST_POINTER_B
        sta SCREEN_B + SPRITE_POINTERS,x
        dex
        bpl .set_pointer
        lda ground_sprites_enabled
        sta SPRITE_ENABLE
}

; ------------------------------------------------------------- let there be light
        jsr recolour_screen_a
        jsr recolour_screen_b
        jsr show_buffer_a
        ldx split_count
        stx split_index
        lda split_line,x
        sta VIC_RASTER
        lda split_colour,x
        sta next_border_colour + 1
.wait_for_blanking
        lda VIC_CONTROL         ; bit 7: line 256 or later
        bpl .wait_for_blanking
        lda split_control,x
        sta VIC_CONTROL         ; picture on
        lda #1
        sta VIC_IRQ_STATUS      ; forget an interrupt that is waiting
        cli
        ; continues with main_loop.asm
