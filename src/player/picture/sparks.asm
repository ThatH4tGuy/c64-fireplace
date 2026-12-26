; ============================================================================
;  Sparks
; ============================================================================
;  They rise from the fire, sway a little and cool down. This file moves them.
;  To be seen they need draw_spark, of which there are two versions.
;
;  The routine 'random' returns with the carry clear, so ADC needs no CLC.
; ============================================================================
SPARK_PAUSE             = 20            ; after one left the screen

!if SPRITE_SPARKS {
SPARK_START_Y           = 94            ; they start up to 31 lines further down
SPARK_MIN_LIFE          = 28            ; and live up to 15 steps longer
} else {
SPARK_START_Y           = 44
SPARK_MIN_LIFE          = 14

; ----------------------------------------------------------------------------
; Put back what was under the sparks in the hidden buffer. The last one that
; was drawn has the lowest number and is removed first.
!zone remove_sparks
remove_sparks
        ldy #0
        ldx hidden_buffer
        beq .buffer_a
        ldx #SPARK_COUNT * 2
.buffer_a
        lda #SPARK_COUNT
        sta temp
.spark  lda spark_address + 1,x
        beq .next
        sta target + 1
        lda spark_address,x
        sta target
        lda spark_background,x
        sta (target),y
        lda spark_background + 1,x
        iny
        sta (target),y
        dey
        sty spark_address + 1,x ; done
.next   inx
        inx
        dec temp
        bne .spark
        rts

}
; ----------------------------------------------------------------------------
; Move all sparks one step and draw them
!zone move_sparks
move_sparks
        ldx #SPARK_COUNT - 1
.spark  dec spark_life,x
        bne .alive

; ---- time is up: a flying spark goes out, a waiting one starts
        jsr random
        ldy spark_y,x
        beq .start
        ldy #0
        sty spark_y,x
        and #31                 ; pause of 1-31 steps
        ora #1
        bne .set_life
.start  and #63
        adc #SPARK_AREA_X
        sta spark_x,x
        lda random_state + 1
        and #31
        adc #SPARK_START_Y
        sta spark_y,x
        jsr random
        and #15
        adc #SPARK_MIN_LIFE
.set_life
        sta spark_life,x

; ---- up by 1-4 lines
.alive  lda spark_y,x
        beq .next
        jsr random
        and #3
        adc #1
        sta temp
        lda spark_y,x
        sec
        sbc temp
        bcc .gone
        beq .gone
        sta spark_y,x

; ---- sideways; the direction changes in one of eight steps
        lda random_state + 1
        and #%00011100
        bne .same_direction
        lda random_state + 1
        and #3
        tay
        lda drift_values,y
        sta spark_drift,x
.same_direction
        lda spark_x,x
        clc
        adc spark_drift,x
        cmp #SPARK_AREA_X + SPARK_AREA_WIDTH
        bcs .gone
        sta spark_x,x
        jsr draw_spark
        jmp .next

.gone   lda #0
        sta spark_y,x
        lda #SPARK_PAUSE
        sta spark_life,x
.next   dex
        bpl .spark
        rts

!if SPRITE_SPARKS {
        !source "src/player/picture/sparks_as_sprites.asm"
} else {
        !source "src/player/picture/sparks_in_bitmap.asm"
}
