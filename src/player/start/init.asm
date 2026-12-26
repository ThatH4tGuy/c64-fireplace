; ============================================================================
;  Start of the program
; ============================================================================
!ifdef PRG {
        * = $0801               ; 2026 SYS 2061
        !word .end_of_line, 2026
        !byte $9e
        !text "2061"
        !byte 0
.end_of_line
        !word 0
} else {
        * = PLAYER
        jmp start               ; from boot.asm
        jmp restart             ; PLAYER_RESTART, from the switcher
}

!zone start
start   sei
        ldx #$ff
        txs
        cld
!ifdef PRG {
        lda #RAM_AND_IO
        sta CPU_PORT
}
        lda #PICTURE_OFF
        sta VIC_CONTROL
        lda #BLACK
        sta BORDER_COLOUR
        sta BACKGROUND_COLOUR
        sta SPRITE_ENABLE       ; 0: no sprites

        lda #DISABLE_ALL_IRQS
        sta CIA1_IRQ_CONTROL
        sta CIA2_IRQ_CONTROL
        lda CIA1_IRQ_CONTROL    ; forget those that are waiting
        lda CIA2_IRQ_CONTROL

        lda #$ff
        sta KEYBOARD_COLUMNS_DIR
        lda #0
        sta KEYBOARD_ROWS_DIR

        ldx #LAST_ZERO_PAGE - FIRST_ZERO_PAGE
        lda #0
.clear_zero_page
        sta FIRST_ZERO_PAGE,x
        dex
        bpl .clear_zero_page

        ldx #FILTER_MODE_VOLUME - SID
.clear_sid
        sta SID,x
        dex
        bpl .clear_sid

        lda #1
        sta random_state        ; must not be 0
        sta phase_countdown
        sta candle_countdown
        sta candle_countdown + 1
        sta candle_countdown + 2
        lda #150
        sta eyes_countdown

        lda #SOUND_ON
        sta volume
        lda #$f4                ; voice 3 goes through the filter: a soft low roar
        sta FILTER_ROUTING
        lda #$20
        sta VOICE_3_SUSTAIN_RELEASE
        lda #$05
        sta VOICE_3_PITCH
        lda #NOISE_ON
        sta VOICE_3_CONTROL

        lda #MULTICOLOUR_40_COLUMNS
        sta VIC_CONTROL_2
        lda #$3f
        sta VIC_BANK_DIR

!ifndef PRG {
; The cartridge can only be read while the KERNAL ROM is visible too, so
; interrupts arrive through its vectors in RAM.
        ldx #0
.copy_switcher
        lda switcher,x
        sta SWITCHER,x
        inx
        bpl .copy_switcher
        jsr lock_timer          ; stays locked from now on

restart ldx #<raster_interrupt  ; another scene: the player has just been replaced
        ldy #>raster_interrupt
        stx KERNAL_IRQ_VECTOR
        sty KERNAL_IRQ_VECTOR + 1
        ldx #<ignore_interrupt  ; the RESTORE key
        ldy #>ignore_interrupt
        stx KERNAL_NMI_VECTOR
        sty KERNAL_NMI_VECTOR + 1

HAS_GROUND_SPRITES = 1          ; used by the camp fire
GROUND_SPRITE_DATA = ROM_GROUND_SPRITES         ; the bank is still selected
COPY_SPRITES_B_LATER = 0
} else {
; In some PRGs the sprites for buffer B go where the colours are now
COPY_SPRITES_B_LATER = GROUND_SPRITES_B = COLOUR_DATA
}

!if HAS_GROUND_SPRITES {
        ldx #0
.copy_first_sprites
        lda GROUND_SPRITE_DATA,x
        sta GROUND_SPRITES_A,x
!if COPY_SPRITES_B_LATER = 0 {
        sta GROUND_SPRITES_B,x
        lda GROUND_SPRITE_DATA + $100,x
        sta GROUND_SPRITES_B + $100,x
}
        inx
        bne .copy_first_sprites

        ldx #3 * 64 - 1
.copy_other_sprites
        lda GROUND_SPRITE_DATA + $100,x
        sta GROUND_SPRITES_A2,x
        dex
        cpx #$ff
        bne .copy_other_sprites
}

!if SPRITE_SPARKS {
!ifdef PRG {
        ldx #63                 ; draw a spark of 2 x 2 pixels
        lda #0
.clear_spark
        sta SPARK_SPRITE_A,x
        dex
        bpl .clear_spark
        lda #%11000000
        sta SPARK_SPRITE_A
        sta SPARK_SPRITE_A + 3
}
} else {
        lda #%01111111
        sta SPRITE_DOUBLE_HEIGHT
        sta SPRITE_DOUBLE_WIDTH
        ldx #GROUND_SPRITE_COUNT - 1
        ldy #(GROUND_SPRITE_COUNT - 1) * 2
.place_ground_sprite
        lda ground_sprite_x,x
        sta SPRITE_X,y
        lda #GROUND_SPRITE_LINE
        sta SPRITE_Y,y
        lda #GROUND_COLOUR
        sta SPRITE_COLOUR,x
        dey
        dey
        dex
        bpl .place_ground_sprite
        lda #GROUND_SPRITE_X_HIGH
        sta SPRITE_X_HIGH
}

!ifdef PRG {
        jsr lock_timer
}
        lda #1                  ; raster interrupts
        sta VIC_IRQ_ENABLE
        ; continues with scene_loader.asm
