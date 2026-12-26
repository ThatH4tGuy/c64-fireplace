; ============================================================================
;  Sparks as sprites, for the scenes with a wall
; ============================================================================
;  The sprites are used twice in every video frame: as sparks in the upper part
;  of the screen, and as ash in the bottom border. The interrupt switches
;  between the two.
; ============================================================================
YELLOW_MIN_LIFE         = 26            ; until then every other spark is yellow

; ----------------------------------------------------------------------------
; Spark X has moved: choose its colour. Orange, then red, and brown at the end.
!zone draw_spark
draw_spark
        lda spark_life,x
        clc
        adc #4
        lsr
        lsr
        lsr
        tay
        lda spark_colours,y
        sta spark_colour,x
        txa
        lsr
        bcc .done               ; even numbers are never yellow
        lda spark_life,x
        cmp #YELLOW_MIN_LIFE
        bcc .done
        lda #YELLOW
        sta spark_colour,x
.done   rts

; ----------------------------------------------------------------------------
; Use sprites 0-5 as sparks
!zone show_spark_sprites
show_spark_sprites
        lda #0
        sta SPRITE_DOUBLE_HEIGHT
        sta SPRITE_DOUBLE_WIDTH
        sta spark_x_high_bits
        sta spark_enable_bits
        ldx #SPARK_COUNT - 1
        ldy #(SPARK_COUNT - 1) * 2
.spark  lda spark_x,x
        asl
        adc #24 + FIRE_X        ; 24: left edge of the bitmap in sprite coordinates
        sta SPRITE_X,y
        rol spark_x_high_bits
        lda spark_y,x
        cmp #1                  ; carry: is it flying?
        rol spark_enable_bits
        adc #40
        sta SPRITE_Y,y
        lda spark_colour,x
        sta SPRITE_COLOUR,x
        lda #SPARK_POINTER_A
        sta SCREEN_A + SPRITE_POINTERS,x
!if SPARK_POINTER_A != SPARK_POINTER_B {
        lda #SPARK_POINTER_B
}
        sta SCREEN_B + SPRITE_POINTERS,x
        dey
        dey
        dex
        bpl .spark
        lda spark_x_high_bits
        sta SPRITE_X_HIGH
        lda spark_enable_bits
        sta SPRITE_ENABLE
        rts

; ----------------------------------------------------------------------------
; Use sprites 0-6 as ash in the border
!zone show_ground_sprites
show_ground_sprites
        lda #%01111111
        sta SPRITE_DOUBLE_HEIGHT
        sta SPRITE_DOUBLE_WIDTH
        lda #GROUND_SPRITE_X_HIGH
        sta SPRITE_X_HIGH
        ldx #GROUND_SPRITE_COUNT - 1
        ldy #(GROUND_SPRITE_COUNT - 1) * 2
.sprite lda ground_sprite_x,x
        sta SPRITE_X,y
        lda #GROUND_SPRITE_LINE
        sta SPRITE_Y,y
        lda #GROUND_COLOUR
        sta SPRITE_COLOUR,x
        lda ground_pointers_a,x
        sta SCREEN_A + SPRITE_POINTERS,x
        txa
        ora #FIRST_POINTER_B
        sta SCREEN_B + SPRITE_POINTERS,x
        dey
        dey
        dex
        bpl .sprite
        lda ground_sprites_enabled
        sta SPRITE_ENABLE
        rts
